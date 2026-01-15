import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ..models import Payout, PayoutAuditLog
from ..utils import log_payout_action
from .payout_service import payout_update_status

logger = logging.getLogger(__name__)


def fail_stuck_payouts(*, hours_threshold: int = 1) -> str:
    """
    Finds and fails payouts stuck in PROCESSING status.
    """
    threshold = timezone.now() - timedelta(hours=hours_threshold)
    stuck_payouts = Payout.objects.filter(
        status=Payout.Status.PROCESSING, updated_at__lt=threshold, archived_at__isnull=True
    )
    count = stuck_payouts.count()
    errors = []

    for payout in stuck_payouts:
        try:
            payout_update_status(
                payout_id=payout.id,
                new_status=Payout.Status.FAILED,
                changed_by_system=True,
                metadata={"reason": "Stuck cleanup"},
                request_id="system_maintenance",
                actor_id="system_maintenance_service",
            )
        except Exception as e:
            errors.append(f"Payout {payout.id}: {e!s}")
            logger.error(f"Failed to fail stuck payout {payout.id}: {e}")

    if errors:
        return f"Fixed {count} stuck payouts, errors: {len(errors)}. First errors: {errors[:3]}"
    return f"Fixed {count} stuck payouts"


def archive_old_payouts(*, days_threshold: int = 365, batch_size: int = 1000) -> str:
    """
    Archives old payouts by marking 'archived_at'.
    Logs the action for audit purposes.
    """
    threshold = timezone.now() - timedelta(days=days_threshold)

    old_payouts_qs = Payout.objects.filter(
        status__in=[Payout.Status.COMPLETED, Payout.Status.FAILED],
        created_at__lt=threshold,
        archived_at__isnull=True,
    )[:batch_size]

    payout_ids = list(old_payouts_qs.values_list("id", flat=True))
    count = len(payout_ids)

    if count == 0:
        return "No payouts to archive"

    now = timezone.now()

    with transaction.atomic():
        # 1. Update archived_at
        updated_count = Payout.objects.filter(id__in=payout_ids).update(archived_at=now)

        # 2. Create audit logs (as batch to avoid N+1 queries)
        # Re-fetch objects to create logs
        archived_payouts = Payout.objects.filter(id__in=payout_ids)

        for payout in archived_payouts:
            log_payout_action(
                payout=payout,
                action=PayoutAuditLog.Action.ARCHIVED,
                changed_by_system=True,
                metadata={"reason": "retention_policy_batch"},
                request_id="system_maintenance",
                actor_id="system_maintenance_service",
            )

    return f"Archived {updated_count} payouts"
