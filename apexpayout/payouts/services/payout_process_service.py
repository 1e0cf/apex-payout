import logging
import time

from django.db import transaction

from ..exceptions import PermanentError, TemporaryError
from ..metrics import (
    payout_completed_total,
    payout_failed_total,
    payout_pending_count,
    payout_processing_count,
    payout_processing_duration_seconds,
)
from ..models import Payout
from .payout_service import payout_update_status

logger = logging.getLogger(__name__)


def payout_process(*, payout_id: int, task_id: str) -> None:
    """
    Orchestrates the payout processing logic.
    """
    start_time = time.time()

    try:
        # 1. State transition to PROCESSING
        with transaction.atomic():
            try:
                payout = Payout.objects.select_for_update().get(id=payout_id)
            except Payout.DoesNotExist:
                logger.error(f"Payout {payout_id} not found")
                return

            if payout.status in [Payout.Status.COMPLETED, Payout.Status.FAILED]:
                logger.info(f"Payout {payout_id} already in final state: {payout.status}")
                return

            payout_update_status(
                payout_id=payout.id,
                new_status=Payout.Status.PROCESSING,
                changed_by_system=True,
                metadata={"task_id": task_id},
            )

            payout_processing_count.inc()
            payout_pending_count.dec()

        # 2. Simulation of Bank API
        try:
            logger.info(f"External API call for payout {payout.id}, amount {payout.amount}")
            time.sleep(5)
            # In real world: response = bank_client.transfer(...)
        except Exception as e:
            if isinstance(e, (PermanentError, TemporaryError)):
                raise e from None
            raise TemporaryError(str(e)) from None

        # 3. State transition to COMPLETED
        with transaction.atomic():
            payout = Payout.objects.select_for_update().get(id=payout_id)
            payout_update_status(
                payout_id=payout.id,
                new_status=Payout.Status.COMPLETED,
                changed_by_system=True,
            )

            payout_processing_count.dec()
            payout_completed_total.labels(currency=str(payout.amount.currency)).inc()
            payout_processing_duration_seconds.observe(time.time() - start_time)

            logger.info(f"Payout {payout_id} successfully processed")

            if payout.webhook_url:
                from ..tasks import send_webhook_notification_task  # Lazy import

                transaction.on_commit(
                    lambda: send_webhook_notification_task.delay(payout.id, "payout.completed")
                )

    except TemporaryError as exc:
        raise exc  # Task should handle retry

    except Exception as exc:
        logger.error(f"Critical error processing payout {payout_id}: {exc}")

        with transaction.atomic():
            try:
                payout = Payout.objects.select_for_update().get(id=payout_id)
                payout.error_details = {"error": str(exc)}
                payout.save(update_fields=["error_details"])

                payout_update_status(
                    payout_id=payout.id,
                    new_status=Payout.Status.FAILED,
                    changed_by_system=True,
                    metadata={"error": str(exc)},
                )

                payout_processing_count.dec()
                payout_failed_total.labels(currency=str(payout.amount.currency)).inc()

                if payout.webhook_url:
                    from ..tasks import send_webhook_notification_task  # Lazy import

                    transaction.on_commit(
                        lambda: send_webhook_notification_task.delay(payout.id, "payout.failed")
                    )
            except Exception as inner_exc:
                logger.error(f"Failed to fail payout {payout_id}: {inner_exc}")

        if isinstance(exc, PermanentError):
            return

        raise exc
