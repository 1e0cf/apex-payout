from typing import Any

from django.db.models import Count, QuerySet, Sum

from ..models import Payout


def get_payout_stats() -> list[dict[str, Any]]:
    """
    Returns cached-ready payout statistics.
    Includes ALL payouts (active + archived) for analytics.
    """
    return list(
        Payout.objects.values("amount_currency", "status").annotate(
            count=Count("id"), total_amount=Sum("amount")
        )
    )


def get_payout_list(*, filters: dict[str, Any] | None = None) -> QuerySet:
    """
    Returns a filtered list of payouts.
    Excludes archived payouts by default (view mode).
    """
    qs = Payout.objects.filter(archived_at__isnull=True)

    if filters:
        status = filters.get("status")
        if status:
            qs = qs.filter(status=status)

    return qs.order_by("-created_at")


def get_payout_detail(*, payout_id: int) -> Payout | None:
    """
    Get payout by ID.
    Only returns if not archived (for UI).
    For admin/audit purposes, use get_active_payout or get_all_payout.
    """
    try:
        return Payout.objects.get(id=payout_id, archived_at__isnull=True)
    except Payout.DoesNotExist:
        return None


def get_all_payouts() -> QuerySet[Payout]:
    """
    Returns all payouts including archived.
    For internal reporting or admin tasks.
    """
    return Payout.objects.all()
