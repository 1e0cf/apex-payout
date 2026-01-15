import pytest
from rest_framework import status
import uuid


from django.conf import settings


@pytest.mark.django_db
class TestIdempotency:
    def test_create_payout_without_idempotency_key_fails(self, api_client):
        payload = {
            "amount": "100.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John Doe"},
        }
        response = api_client.post("/api/payouts/payouts/", payload, format="json")

        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json() == {"error": f"{header_name} header required for this operation"}

    def test_create_payout_with_idempotency_key_success(self, api_client):
        payload = {
            "amount": "100.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John Doe"},
        }
        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        # Django test client converts header to HTTP_X_... format
        django_header = f"HTTP_{header_name.upper().replace('-', '_')}"
        headers = {django_header: str(uuid.uuid4())}
        response = api_client.post("/api/payouts/payouts/", payload, format="json", **headers)

        assert response.status_code == status.HTTP_201_CREATED

    def test_create_payout_idempotency_works(self, api_client):
        payload = {
            "amount": "100.00",
            "currency": "USD",
            "recipient_details": {"account_number": "1234567890", "account_holder": "John Doe"},
        }
        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        django_header = f"HTTP_{header_name.upper().replace('-', '_')}"
        key = str(uuid.uuid4())
        headers = {django_header: key}

        # First request
        response1 = api_client.post("/api/payouts/payouts/", payload, format="json", **headers)
        assert response1.status_code == status.HTTP_201_CREATED
        data1 = response1.json()

        # Second request with same key
        response2 = api_client.post("/api/payouts/payouts/", payload, format="json", **headers)
        assert response2.status_code == status.HTTP_201_CREATED
        data2 = response2.json()

        assert data1["id"] == data2["id"]
