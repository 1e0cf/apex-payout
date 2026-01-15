import pytest
from rest_framework import status

from apexpayout.payouts.models import Payout


@pytest.mark.django_db
class TestPayoutRetrieve:
    def test_retrieve_payout_success(self, api_client, payout_factory):
        payout = payout_factory()
        response = api_client.get(f"/api/payouts/payouts/{payout.id}/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["id"] == payout.id
        assert response.data["amount"] == "100.00"

    def test_retrieve_non_existent_payout(self, api_client):
        response = api_client.get("/api/payouts/payouts/999/")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_retrieve_archived_payout_returns_404(self, api_client, payout_factory):
        from django.utils import timezone

        payout = payout_factory(archived_at=timezone.now())
        response = api_client.get(f"/api/payouts/payouts/{payout.id}/")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_retrieve_archived_payout_returns_404(self, api_client, payout_factory):
        from django.utils import timezone

        payout = payout_factory(archived_at=timezone.now())
        response = api_client.get(f"/api/payouts/payouts/{payout.id}/")
        assert response.status_code == status.HTTP_404_NOT_FOUND
