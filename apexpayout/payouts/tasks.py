import logging

from celery import Task, shared_task

from .models import Payout
from .services.maintenance_service import archive_old_payouts, fail_stuck_payouts
from .services.payout_process_service import payout_process
from .services.webhook_service import send_webhook_notification

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=5,
    retry_backoff=True,
    retry_backoff_max=3600,
    retry_jitter=True,
    name="apexpayout.payouts.tasks.process_payout_task",
)
def process_payout_task(self: Task, payout_id: int) -> None:
    """
    Thin wrapper for payout processing service with retry logic.
    """
    try:
        payout_process(payout_id=payout_id, task_id=self.request.id)
    except Exception as exc:
        # We only retry if the service re-raised the exception
        raise self.retry(exc=exc) from None


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    name="apexpayout.payouts.tasks.send_webhook_notification_task",
)
def send_webhook_notification_task(self: Task, payout_id: int, event_type: str) -> None:
    """
    Thin wrapper for webhook notification service.
    """
    try:
        payout = Payout.objects.get(id=payout_id)
        send_webhook_notification(payout=payout, event_type=event_type)
    except Payout.DoesNotExist:
        return
    except Exception as exc:
        raise self.retry(exc=exc) from None


# --- Periodic Tasks ---


@shared_task(name="apexpayout.payouts.tasks.check_stuck_payouts")
def check_stuck_payouts() -> str:
    return fail_stuck_payouts()


@shared_task(name="apexpayout.payouts.tasks.archive_old_payouts")
def archive_old_payouts_task() -> str:
    return archive_old_payouts()
