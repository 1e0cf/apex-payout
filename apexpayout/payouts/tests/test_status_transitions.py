from decimal import Decimal

import pytest
from rest_framework import status
from django.conf import settings

from apexpayout.payouts.models import Payout


@pytest.mark.django_db
class TestPayoutStatusTransitions:
    def test_patch_status_valid_transition(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.PENDING)
        payload = {"status": Payout.Status.PROCESSING}
        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        django_header = f"HTTP_{header_name.upper().replace('-', '_')}"
        headers = {django_header: "test-key-1"}
        response = api_client.patch(
            f"/api/payouts/payouts/{payout.id}/", payload, format="json", **headers
        )
        assert response.status_code == status.HTTP_200_OK
        payout.refresh_from_db()
        assert payout.status == Payout.Status.PROCESSING

    def test_patch_status_invalid_transition(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.COMPLETED)
        payload = {"status": Payout.Status.PENDING}
        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        django_header = f"HTTP_{header_name.upper().replace('-', '_')}"
        headers = {django_header: "test-key-2"}
        response = api_client.patch(
            f"/api/payouts/payouts/{payout.id}/", payload, format="json", **headers
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_patch_status_to_same_status(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.PENDING)
        payload = {"status": Payout.Status.PENDING}
        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        django_header = f"HTTP_{header_name.upper().replace('-', '_')}"
        headers = {django_header: "test-key-3"}
        response = api_client.patch(
            f"/api/payouts/payouts/{payout.id}/", payload, format="json", **headers
        )
        # should be 400 because PENDING to PENDING is not in allowed_transitions
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_cannot_update_other_fields_via_patch(self, api_client, payout_factory):
        payout = payout_factory(amount="100.00")
        payload = {"amount": "500.00"}
        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        django_header = f"HTTP_{header_name.upper().replace('-', '_')}"
        headers = {django_header: "test-key-4"}
        response = api_client.patch(
            f"/api/payouts/payouts/{payout.id}/", payload, format="json", **headers
        )
        # Serializer for patch only has 'status' field, so 'amount' should be ignored
        assert response.status_code == status.HTTP_200_OK
        payout.refresh_from_db()
        assert payout.amount.amount == Decimal("100.00")
