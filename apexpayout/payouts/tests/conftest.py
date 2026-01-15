from typing import Any

import pytest
from djmoney.money import Money
from rest_framework.test import APIClient

from apexpayout.payouts.models import Payout


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def payout_factory() -> Any:
    def _create_payout(**kwargs: Any) -> Payout:
        amount_val = kwargs.pop("amount", "100.00")
        currency_val = kwargs.pop("currency", "USD")

        if isinstance(amount_val, Money):
            money_obj = amount_val
        else:
            money_obj = Money(amount_val, currency_val)

        defaults = {
            "amount": money_obj,
            "recipient_details": {"account_number": "1234567890", "account_holder": "John Doe"},
            "archived_at": kwargs.pop("archived_at", None),
        }
        defaults.update(kwargs)
        return Payout.objects.create(**defaults)

    return _create_payout
