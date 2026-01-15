import pytest
from rest_framework import status

from apexpayout.payouts.models import Payout


@pytest.mark.django_db
class TestPayoutList:
    def test_list_payouts_returns_all(self, api_client, payout_factory):
        payout_factory()
        payout_factory()
        response = api_client.get("/api/payouts/payouts/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 2

    def test_filter_by_status(self, api_client, payout_factory):
        payout_factory(status=Payout.Status.PENDING)
        payout_factory(status=Payout.Status.COMPLETED)
        response = api_client.get("/api/payouts/payouts/?status=PENDING")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["status"] == "PENDING"

    def test_pagination_works(self, api_client, payout_factory):
        for _ in range(15):
            payout_factory()
        response = api_client.get("/api/payouts/payouts/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 10  # PAGE_SIZE is 10
        assert response.data["next"] is not None

    def test_ordering_by_created_at(self, api_client, payout_factory):
        p1 = payout_factory()
        p2 = payout_factory()
        response = api_client.get("/api/payouts/payouts/")
        # Ordering is -created_at
        assert response.data["results"][0]["id"] == p2.id
        assert response.data["results"][1]["id"] == p1.id
