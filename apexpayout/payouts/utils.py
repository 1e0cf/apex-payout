from typing import Any

from .models import Payout, PayoutAuditLog


def log_payout_action(
    payout: Payout,
    action: str,
    old_status: str | None = None,
    new_status: str | None = None,
    changed_by_system: bool = False,
    request: Any | None = None,
    metadata: dict[str, Any] | None = None,
    request_id: str | None = None,
    actor_id: str | None = None,
) -> PayoutAuditLog:
    """
    Helper to create an audit log entry for a Payout.
    Supports payload snapshot and request_id correlation.
    """
    ip_address = None
    user_agent = None

    if request:
        # Extract IP and User-Agent from request object
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(",")[0]
        else:
            ip_address = request.META.get("REMOTE_ADDR")
        user_agent = request.META.get("HTTP_USER_AGENT")

        # Auto-extract request_id from request if available (from structlog middleware context)
        if not request_id and hasattr(request, "request_id"):
            request_id = request.request_id

    # Create a snapshot of the payout state (Event Sourcing light)
    # Using dict comprehension to avoid deep nesting of Money objects
    payload_snapshot = {
        "id": payout.id,
        "status": payout.status,
        "amount": str(payout.amount),
        "currency": str(payout.amount.currency) if payout.amount else None,
        "recipient_details": payout.recipient_details,
        "description": payout.description,
        "archived_at": payout.archived_at.isoformat() if payout.archived_at else None,
        "created_at": payout.created_at.isoformat() if payout.created_at else None,
        "updated_at": payout.updated_at.isoformat() if payout.updated_at else None,
    }

    return PayoutAuditLog.objects.create(
        payout=payout,
        action=action,
        old_status=old_status,
        new_status=new_status,
        changed_by_system=changed_by_system,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata=metadata or {},
        payload=payload_snapshot,
        request_id=request_id,
        actor_id=actor_id,
    )
