import moneyed
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from djmoney.models.fields import MoneyField


class Payout(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        PROCESSING = "PROCESSING", _("Processing")
        COMPLETED = "COMPLETED", _("Completed")
        FAILED = "FAILED", _("Failed")

    amount = MoneyField(
        max_digits=15,
        decimal_places=2,
        default_currency=moneyed.USD,
        verbose_name=_("Amount"),
    )

    recipient_details: models.JSONField = models.JSONField(
        verbose_name=_("Recipient Details"),
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_("Status"),
    )
    description = models.TextField(
        null=True,
        blank=True,
        validators=[MaxLengthValidator(500)],
        verbose_name=_("Description"),
    )

    error_details = models.JSONField(
        null=True,
        blank=True,
        verbose_name=_("Error Details"),
    )

    webhook_url = models.URLField(
        null=True,
        blank=True,
        verbose_name=_("Webhook URL"),
    )
    webhook_secret = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name=_("Webhook Secret"),
    )
    webhook_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Webhook Sent At"),
    )
    webhook_response_status = models.IntegerField(
        null=True,
        blank=True,
        verbose_name=_("Webhook Response Status"),
    )
    webhook_retry_count = models.IntegerField(
        default=0,
        verbose_name=_("Webhook Retry Count"),
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created at"),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated at"),
    )

    archived_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name=_("Archived at"),
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["-created_at"]),
            models.Index(fields=["archived_at"]),
        ]
        verbose_name = _("Payout")
        verbose_name_plural = _("Payouts")

    def __str__(self) -> str:
        return f"Payout {self.id}: {self.amount} ({self.status})"

    def can_transition_to(self, new_status: str) -> bool:
        """
        Validates the state machine transitions.
        """
        allowed_transitions: dict[str, list[str]] = {
            self.Status.PENDING: [self.Status.PROCESSING, self.Status.FAILED],
            self.Status.PROCESSING: [self.Status.COMPLETED, self.Status.FAILED],
            self.Status.FAILED: [self.Status.PENDING],
            self.Status.COMPLETED: [],
        }
        return new_status in allowed_transitions.get(self.status, [])


class PayoutAuditLog(models.Model):
    class Action(models.TextChoices):
        CREATED = "CREATED", _("Created")
        STATUS_CHANGED = "STATUS_CHANGED", _("Status Changed")
        UPDATED = "UPDATED", _("Updated")
        DELETED = "DELETED", _("Deleted")
        ARCHIVED = "ARCHIVED", _("Archived")

    payout = models.ForeignKey(
        Payout,
        on_delete=models.CASCADE,
        related_name="audit_logs",
        verbose_name=_("Payout"),
    )
    action = models.CharField(
        max_length=20,
        choices=Action.choices,
        verbose_name=_("Action"),
    )

    old_status = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name=_("Old Status"),
    )
    new_status = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name=_("New Status"),
    )

    request_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        db_index=True,
        verbose_name=_("Request ID"),
    )

    changed_by_system = models.BooleanField(
        default=False,
        verbose_name=_("Changed by System"),
    )

    actor_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name=_("Actor ID"),
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name=_("IP Address"),
    )
    user_agent = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("User Agent"),
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_("Metadata"),
    )

    payload = models.JSONField(
        null=True,
        blank=True,
        verbose_name=_("Snapshot Payload"),
    )

    timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_("Timestamp"),
    )

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = _("Payout Audit Log")
        verbose_name_plural = _("Payout Audit Logs")
        indexes = [
            models.Index(fields=["payout", "timestamp"]),
            models.Index(fields=["request_id"]),
        ]
