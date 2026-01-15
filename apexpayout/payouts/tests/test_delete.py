import pytest
from rest_framework import status

from apexpayout.payouts.models import Payout


@pytest.mark.django_db
class TestPayoutArchive:
    def test_archive_pending_payout(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.PENDING)
        response = api_client.delete(f"/api/payouts/payouts/{payout.id}/")

        assert response.status_code == status.HTTP_204_NO_CONTENT

        payout.refresh_from_db()
        assert payout.archived_at is not None
        assert Payout.objects.filter(archived_at__isnull=True).count() == 0

    def test_archive_failed_payout(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.FAILED)
        response = api_client.delete(f"/api/payouts/payouts/{payout.id}/")

        assert response.status_code == status.HTTP_204_NO_CONTENT
        payout.refresh_from_db()
        assert payout.archived_at is not None

    def test_archive_completed_payout(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.COMPLETED)
        response = api_client.delete(f"/api/payouts/payouts/{payout.id}/")

        assert response.status_code == status.HTTP_204_NO_CONTENT
        payout.refresh_from_db()
        assert payout.archived_at is not None

    def test_archive_processing_payout(self, api_client, payout_factory):
        payout = payout_factory(status=Payout.Status.PROCESSING)
        response = api_client.delete(f"/api/payouts/payouts/{payout.id}/")

        assert response.status_code == status.HTTP_204_NO_CONTENT
        payout.refresh_from_db()
        assert payout.archived_at is not None
