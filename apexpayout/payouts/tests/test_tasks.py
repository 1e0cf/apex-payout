from unittest.mock import MagicMock, patch

import pytest
from djmoney.money import Money

from apexpayout.payouts.exceptions import PermanentError
from apexpayout.payouts.models import Payout
from apexpayout.payouts.tasks import process_payout_task


@pytest.mark.django_db(transaction=True)
class TestPayoutTasks:
    @patch("time.sleep", return_value=None)
    def test_process_payout_completes_successfully(self, mock_sleep, payout_factory):
        payout = payout_factory(status=Payout.Status.PENDING)
        process_payout_task(payout.id)
        payout.refresh_from_db()
        assert payout.status == Payout.Status.COMPLETED

    def test_process_payout_handles_nonexistent_id(self):
        process_payout_task(9999)

    @patch("apexpayout.payouts.tasks.process_payout_task.retry")
    @patch("apexpayout.payouts.models.Payout.objects.select_for_update")
    def test_process_payout_retry_on_error(self, mock_select, mock_retry):
        payout = Payout.objects.create(amount=Money(100, "USD"), recipient_details={"a": "b"})
        mock_query = MagicMock()
        mock_query.get.side_effect = Exception("DB Error")
        mock_select.return_value = mock_query
        mock_retry.side_effect = Exception("Retry called")
        with pytest.raises(Exception, match="Retry called"):
            process_payout_task(payout.id)
        assert mock_retry.called

    @patch("time.sleep", side_effect=PermanentError("Critical failure"))
    def test_process_payout_sets_failed_on_permanent_error(self, mock_sleep, payout_factory):
        payout = payout_factory(status=Payout.Status.PENDING)
        process_payout_task(payout.id)
        payout.refresh_from_db()
        assert payout.status == Payout.Status.FAILED
        assert "Critical failure" in str(payout.error_details)
