import pytest
from django.utils.crypto import get_random_string
from rest_framework import status


@pytest.mark.django_db
class TestPayoutValidation:
    def test_create_payout_negative_amount(self, api_client):
        payload = {
            "amount": "-100.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_zero_amount(self, api_client):
        payload = {
            "amount": "0.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_exceeds_limit(self, api_client):
        payload = {
            "amount": "1000001.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_invalid_currency(self, api_client):
        payload = {
            "amount": "100.00",
            "currency": "XYZ",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_empty_recipient(self, api_client):
        payload = {"amount": "100.00", "currency": "USD", "recipient_details": {}}
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_invalid_account_number(self, api_client):
        payload = {
            "amount": "100.00",
            "currency": "USD",
            "recipient_details": {"account_number": "abc1234567", "account_holder": "John"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_kzt_below_minimum(self, api_client):
        payload = {
            "amount": "500.00",
            "currency": "KZT",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_payout_description_too_long(self, api_client):
        payload = {
            "amount": "100.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John"},
            "description": get_random_string(501),
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
