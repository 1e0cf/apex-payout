from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone
from djmoney.money import Money

from ..models import Payout, PayoutAuditLog
from ..utils import log_payout_action


def payout_create(
    *,
    amount: Decimal,
    currency: str,
    recipient_details: dict[str, Any],
    description: str | None = None,
    webhook_url: str | None = None,
    request: Any | None = None,
    request_id: str | None = None,
    actor_id: str = "system",
) -> tuple[Payout, bool]:
    """
    Creates a new Payout.
    Idempotency is now handled by middleware at the API level.
    """
    with transaction.atomic():
        payout = Payout.objects.create(
            amount=Money(amount, currency),
            recipient_details=recipient_details,
            description=description,
            webhook_url=webhook_url,
        )

        log_payout_action(
            payout=payout,
            action=PayoutAuditLog.Action.CREATED,
            new_status=payout.status,
            request=request,
            request_id=request_id,
            actor_id=actor_id,
        )

        from ..tasks import process_payout_task  # Lazy import to avoid circular dependency

        transaction.on_commit(lambda: process_payout_task.delay(payout.id))

    return payout, True


def payout_update_status(
    *,
    payout_id: int,
    new_status: str,
    request: Any | None = None,
    changed_by_system: bool = False,
    metadata: dict[str, Any] | None = None,
    request_id: str | None = None,
    actor_id: str = "system",
) -> Payout | None:
    """
    Updates payout status with validation and logging.
    Works with ID to ensure fresh instance in async tasks.
    """
    try:
        # Select for update to handle concurrent updates safely
        payout = Payout.objects.select_for_update().get(id=payout_id, archived_at__isnull=True)
    except Payout.DoesNotExist:
        return None

    if not payout.can_transition_to(new_status):
        raise ValueError(f"Transition from {payout.status} to {new_status} is not allowed.")

    old_status = payout.status
    payout.status = new_status
    payout.save(update_fields=["status", "updated_at"])

    log_payout_action(
        payout=payout,
        action=PayoutAuditLog.Action.STATUS_CHANGED,
        old_status=old_status,
        new_status=new_status,
        request=request,
        changed_by_system=changed_by_system,
        metadata=metadata,
        request_id=request_id,
        actor_id=actor_id,
    )

    return payout


def payout_retry(
    *,
    payout_id: int,
    request: Any | None = None,
    request_id: str | None = None,
) -> Payout | None:
    """
    Resets a FAILED payout to PENDING and triggers processing.
    """
    try:
        payout = Payout.objects.get(id=payout_id, archived_at__isnull=True)
    except Payout.DoesNotExist:
        return None

    if payout.status != Payout.Status.FAILED:
        raise ValueError("Only FAILED payouts can be retried.")

    with transaction.atomic():
        # Use the generic update function to avoid code duplication
        updated_payout = payout_update_status(
            payout_id=payout.id,
            new_status=Payout.Status.PENDING,
            request=request,
            metadata={"reason": "Manual retry"},
            request_id=request_id,
            actor_id="user",
        )

        from ..tasks import process_payout_task  # Lazy import to avoid circular dependency

        transaction.on_commit(lambda: process_payout_task.delay(updated_payout.id))

    return updated_payout


def payout_archive(
    *,
    payout_id: int,
    request: Any | None = None,
    request_id: str | None = None,
    actor_id: str = "system",
) -> Payout | None:
    """
    Archives a payout by marking 'archived_at' timestamp.
    This is the new way to handle data retention instead of copying to ArchivedPayout model.
    """
    try:
        payout = Payout.objects.get(id=payout_id, archived_at__isnull=True)
    except Payout.DoesNotExist:
        return None

    with transaction.atomic():
        payout.archived_at = timezone.now()
        payout.save(update_fields=["archived_at", "updated_at"])

        log_payout_action(
            payout=payout,
            action=PayoutAuditLog.Action.ARCHIVED,
            request=request,
            request_id=request_id,
            actor_id=actor_id,
            metadata={"reason": "retention_policy"},
        )

    return payout
