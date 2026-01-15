import hashlib
import hmac
import json
import logging

import requests
from django.utils import timezone

from ..models import Payout

logger = logging.getLogger(__name__)


def send_webhook_notification(*, payout: Payout, event_type: str) -> None:
    """
    Business logic for preparing and sending webhooks.
    """
    if not payout.webhook_url:
        return

    payload = {
        "event": event_type,
        "payout_id": payout.id,
        "amount": str(payout.amount.amount),
        "currency": str(payout.amount.currency),
        "status": payout.status,
        "timestamp": timezone.now().isoformat(),
    }

    body = json.dumps(payload)
    signature = ""

    if payout.webhook_secret:
        signature = hmac.new(
            payout.webhook_secret.encode(), body.encode(), hashlib.sha256
        ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Signature": signature,
    }

    try:
        response = requests.post(payout.webhook_url, data=body, headers=headers, timeout=10)

        payout.webhook_sent_at = timezone.now()
        payout.webhook_response_status = response.status_code
        payout.save(update_fields=["webhook_sent_at", "webhook_response_status"])

        if not (200 <= response.status_code < 300):
            logger.warning(f"Webhook for payout {payout.id} returned status {response.status_code}")

    except Exception as exc:
        logger.error(f"Failed to send webhook for payout {payout.id}: {exc}")
        payout.webhook_retry_count += 1
        payout.save(update_fields=["webhook_retry_count"])
        raise exc
