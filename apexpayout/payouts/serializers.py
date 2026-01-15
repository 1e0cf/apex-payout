from typing import Any

from django.conf import settings
from djmoney.contrib.django_rest_framework import MoneyField
from rest_framework import serializers

from .models import Payout, PayoutAuditLog


class PayoutDetailSerializer(serializers.ModelSerializer[Payout]):
    """
    Detailed serializer for Payout model.
    Used for retrieving and listing payouts.
    """

    amount = MoneyField(max_digits=15, decimal_places=2)
    currency = serializers.CharField(source="amount_currency", max_length=3)

    class Meta:
        model = Payout
        fields = [
            "id",
            "amount",
            "currency",
            "recipient_details",
            "status",
            "description",
            "webhook_url",
            "error_details",
            "created_at",
            "updated_at",
            "archived_at",
        ]
        read_only_fields = fields


class PayoutCreateSerializer(serializers.ModelSerializer[Payout]):
    """
    Serializer for creating and updating payouts.
    Contains only writable fields to provide a clean schema for Postman.
    """

    amount = MoneyField(max_digits=15, decimal_places=2)
    currency = serializers.CharField(source="amount_currency", max_length=3)

    class Meta:
        model = Payout
        fields = [
            "amount",
            "currency",
            "recipient_details",
            "description",
            "webhook_url",
        ]

    def validate_amount(self, value: Any) -> Any:
        # value is a Money object here
        if value.amount <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")

        # Re-enforcing limits as required by business logic and tests
        if value.amount > 1000000:
            raise serializers.ValidationError("Amount exceeds maximum limit of 1,000,000.00")

        return value

    def validate(self, attrs: Any) -> Any:
        # Cross-field validation for KZT minimum
        amount = attrs.get("amount")
        currency = attrs.get("amount_currency")  # source of 'currency' field is 'amount_currency'

        if amount and currency == "KZT" and amount.amount < 1000:
            raise serializers.ValidationError({"amount": "Minimum amount for KZT is 1,000.00"})

        return attrs

    def validate_currency(self, value: str) -> str:
        value = value.upper()
        # Support all configured currencies
        if value not in getattr(settings, "CURRENCIES", []):
            raise serializers.ValidationError(f"Currency {value} is not supported.")
        return value

    def validate_recipient_details(self, value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise serializers.ValidationError("Recipient details must be a JSON object.")

        required_keys = ["account_number", "account_holder"]
        for key in required_keys:
            if key not in value or not value[key]:
                raise serializers.ValidationError(
                    f"Field '{key}' is required in recipient_details."
                )

        account_number = str(value["account_number"])
        if not account_number.isdigit():
            raise serializers.ValidationError("Account number must contain only digits.")
        # Allow account numbers from 5 to 30 digits for testing flexibility
        if not (5 <= len(account_number) <= 30):
            raise serializers.ValidationError(
                "Account number length must be between 5 and 30 digits."
            )

        return value


class PayoutStatusUpdateSerializer(serializers.ModelSerializer[Payout]):
    """
    Serializer for updating payout status.

    Allows manual status transitions for testing or admin purposes.
    Validates status transitions based on payout workflow rules.
    """

    class Meta:
        model = Payout
        fields = ["status"]

    def validate_status(self, value: str) -> str:
        if self.instance and not self.instance.can_transition_to(value):
            raise serializers.ValidationError(
                f"Transition from {self.instance.status} to {value} is not allowed."
            )
        return value


class PayoutAuditLogSerializer(serializers.ModelSerializer[PayoutAuditLog]):
    """
    Serializer for payout audit logs.

    Provides complete history of all actions performed on a payout,
    including status changes, creation, archiving, and retries.

    Fields:
        - payout: Reference to the parent payout
        - action: Type of action (CREATED, STATUS_CHANGED, ARCHIVED, RETRIED)
        - old_status: Previous status before change
        - new_status: New status after change
        - changed_by_system: Boolean indicating if system or user initiated
        - ip_address: IP address of the request (if available)
        - user_agent: User agent string (if available)
        - metadata: Additional context about the action
        - timestamp: When the action occurred
        - request_id: Unique request identifier for tracing
        - actor_id: Identifier of who performed the action
        - payload: Full payload sent with the request
    """

    class Meta:
        model = PayoutAuditLog
        fields = "__all__"
