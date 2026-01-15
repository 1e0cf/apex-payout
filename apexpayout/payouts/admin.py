from django.contrib import admin
from django.db import transaction
from django.utils import timezone
from django.utils.html import format_html

from .models import Payout, PayoutAuditLog


class PayoutAuditLogInline(admin.TabularInline):
    model = PayoutAuditLog
    readonly_fields = (
        "action",
        "old_status",
        "new_status",
        "changed_by_system",
        "timestamp",
        "request_id",
    )
    extra = 0
    can_delete = False


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "amount_display",
        "status_colored",
        "created_at",
        "archived_at",
    )
    list_filter = ("status", "created_at", "archived_at")
    search_fields = ("id", "recipient_details__account_number")
    readonly_fields = ("id", "created_at", "updated_at", "archived_at")
    inlines = [PayoutAuditLogInline]

    fieldsets = (
        ("Payment Info", {"fields": ("id", "amount", "currency", "description")}),
        ("Recipient", {"fields": ("recipient_details",)}),
        ("Status & Errors", {"fields": ("status", "error_details")}),
        (
            "Webhook",
            {
                "fields": (
                    "webhook_url",
                    "webhook_secret",
                    "webhook_sent_at",
                    "webhook_response_status",
                    "webhook_retry_count",
                )
            },
        ),
        (
            "Metadata & Retention",
            {"fields": ("created_at", "updated_at", "archived_at")},
        ),
    )

    def amount_display(self, obj):
        return f"{obj.amount:,.2f} {obj.currency}"

    amount_display.short_description = "Amount"

    def status_colored(self, obj):
        colors = {
            Payout.Status.PENDING: "orange",
            Payout.Status.PROCESSING: "blue",
            Payout.Status.COMPLETED: "green",
            Payout.Status.FAILED: "red",
        }
        color = colors.get(obj.status, "black")
        return format_html('<b style="color: {};">{}</b>', color, obj.status)

    status_colored.short_description = "Status"

    actions = ["retry_payouts", "archive_selected"]

    @admin.action(description="Retry selected failed payouts")
    def retry_payouts(self, request, queryset):
        from .tasks import process_payout_task  # Lazy import

        count = 0
        for payout in queryset.filter(status=Payout.Status.FAILED, archived_at__isnull=True):
            with transaction.atomic():
                payout.status = Payout.Status.PENDING
                payout.save()
                transaction.on_commit(lambda p_id=payout.id: process_payout_task.delay(p_id))
                count += 1

        self.message_user(request, f"Triggered retry for {count} payouts.")

    @admin.action(description="Archive selected payouts (soft)")
    def archive_selected(self, request, queryset):
        active_queryset = queryset.filter(archived_at__isnull=True)
        count = active_queryset.count()

        active_queryset.update(archived_at=timezone.now())

        self.message_user(request, f"Archived {count} payouts.")


@admin.register(PayoutAuditLog)
class PayoutAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "payout",
        "action",
        "old_status",
        "new_status",
        "timestamp",
        "ip_address",
        "request_id",
    )
    list_filter = ("action", "timestamp", "changed_by_system")
    readonly_fields = (
        "payout",
        "action",
        "old_status",
        "new_status",
        "changed_by_system",
        "ip_address",
        "user_agent",
        "metadata",
        "timestamp",
        "request_id",
        "actor_id",
        "payload",
    )
    search_fields = ("request_id", "payout__id")
