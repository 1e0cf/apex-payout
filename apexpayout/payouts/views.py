from typing import Any

from django.core.cache import cache
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiExample, extend_schema
from drf_spectacular.types import OpenApiTypes
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apexpayout.api.decorators.idempotency import idempotent

from .models import Payout
from .selectors.payout_selector import get_payout_detail, get_payout_list, get_payout_stats
from .serializers import (
    PayoutAuditLogSerializer,
    PayoutCreateSerializer,
    PayoutDetailSerializer,
    PayoutStatusUpdateSerializer,
)
from .services.payout_service import (
    payout_archive,
    payout_create,
    payout_retry,
    payout_update_status,
)


class PayoutViewSet(viewsets.ModelViewSet):
    """
    Payout Management ViewSet

    Provides CRUD operations for payout requests with asynchronous processing.

    ## Operations

    - **Create**: `POST /api/payouts/payouts/` - Create new payout
    - **List**: `GET /api/payouts/payouts/` - List payouts (filter by status)
    - **Retrieve**: `GET /api/payouts/payouts/{id}/` - Get payout details
    - **Update**: `PATCH /api/payouts/payouts/{id}/` - Update payout status
    - **Delete**: `DELETE /api/payouts/payouts/{id}/` - Archive payout (soft delete)

    ## Custom Actions

    - **Audit**: `GET /api/payouts/payouts/{id}/audit/` - View audit trail
    - **Retry**: `POST /api/payouts/payouts/{id}/retry/` - Retry failed payout
    - **Stats**: `GET /api/payouts/payouts/stats/` - Get cached statistics

    ## Filtering & Ordering

    - Filter by: `status` (PENDING, PROCESSING, COMPLETED, FAILED)
    - Order by: `created_at` (default: -created_at)
    """

    queryset = Payout.objects.all()
    serializer_class = PayoutDetailSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.action in ["create", "update"]:
            return PayoutCreateSerializer
        if self.action == "partial_update":
            return PayoutStatusUpdateSerializer
        if self.action == "audit":
            return PayoutAuditLogSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        """
        Overridden to filter out archived payouts by default.
        """
        return get_payout_list()

    @extend_schema(
        summary="Retrieve payout details",
        description="Get details of a specific payout. Returns 404 if payout is archived or doesn't exist.",
        responses={200: PayoutDetailSerializer},
    )
    def retrieve(self, request, *args, **kwargs):
        """
        Ensure we only retrieve active payouts.
        """
        instance = get_payout_detail(payout_id=kwargs["pk"])
        if not instance:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @extend_schema(
        summary="List payouts",
        description="List all active payouts (non-archived). Supports filtering by status and ordering.",
        responses={200: PayoutDetailSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Create a new payout",
        description="""
Create a new payout request. 
The payout is created with status `PENDING` and immediately queued for asynchronous processing.
Idempotency: Use `X-Idempotency-Key` header to safely retry requests.
        """,
        request=PayoutCreateSerializer,
        responses={201: PayoutDetailSerializer},
        examples=[
            OpenApiExample(
                "Successful Payout Creation",
                request_only=True,
                value={
                    "amount": "1500.00",
                    "currency": "USD",
                    "recipient_details": {
                        "account_number": "1234567890",
                        "account_holder": "John Doe",
                    },
                    "description": "Monthly salary payment",
                    "webhook_url": "https://your-app.com/webhooks/payouts",
                },
            ),
            OpenApiExample(
                "Payout Response",
                response_only=True,
                status_codes=["201"],
                value={
                    "id": 1,
                    "amount": "1500.00",
                    "currency": "USD",
                    "recipient_details": {
                        "account_number": "1234567890",
                        "account_holder": "John Doe",
                    },
                    "status": "PENDING",
                    "description": "Monthly salary payment",
                    "webhook_url": "https://your-app.com/webhooks/payouts",
                    "error_details": None,
                    "created_at": "2026-01-15T13:42:19Z",
                    "updated_at": "2026-01-15T13:42:19Z",
                    "archived_at": None,
                },
            ),
        ],
    )
    @idempotent
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Extract request_id from middleware (structlog)
        request_id = getattr(request, "request_id", None)
        # Identify actor
        actor_id = f"user:{request.user.id}" if request.user.is_authenticated else "guest"

        payout, created = payout_create(
            amount=serializer.validated_data["amount"].amount,
            currency=serializer.validated_data["amount"].currency.code,
            recipient_details=serializer.validated_data["recipient_details"],
            description=serializer.validated_data.get("description"),
            webhook_url=serializer.validated_data.get("webhook_url"),
            request=request,
            request_id=request_id,
            actor_id=actor_id,
        )

        response_serializer = PayoutDetailSerializer(payout)
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(response_serializer.data, status=status_code)

    @extend_schema(
        summary="Update payout status",
        description="Manually update payout status. Workflow constraints apply.",
        request=PayoutStatusUpdateSerializer,
        responses={200: PayoutDetailSerializer},
    )
    @idempotent
    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data.get("status")
        if new_status:
            request_id = getattr(request, "request_id", None)
            actor_id = f"user:{request.user.id}" if request.user.is_authenticated else "guest"

            try:
                payout_update_status(
                    payout_id=instance.id,
                    new_status=new_status,
                    request=request,
                    request_id=request_id,
                    actor_id=actor_id,
                )
            except ValueError as e:
                return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

            # Refresh instance from DB
            instance.refresh_from_db()

        return Response(PayoutDetailSerializer(instance).data)

    @extend_schema(
        summary="Archive payout (soft delete)",
        description="Archive a payout instead of deleting it. Maintains audit trail for compliance.",
        responses={204: None},
    )
    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """
        Instead of physical deletion, we use archiving.
        This is safe and follows Data Retention best practices.
        """
        instance = self.get_object()

        request_id = getattr(request, "request_id", None)
        actor_id = f"user:{request.user.id}" if request.user.is_authenticated else "guest"

        try:
            payout_archive(
                payout_id=instance.id,
                request=request,
                request_id=request_id,
                actor_id=actor_id,
            )
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Get payout audit logs",
        description="Retrieve complete audit trail for a payout. Includes creation, status changes, and retries.",
        responses={200: PayoutAuditLogSerializer(many=True)},
    )
    @action(detail=True, methods=["get"])
    def audit(self, request: Request, pk: int | None = None) -> Response:
        # Archive records can be viewed in audit even if payout is archived
        try:
            payout = Payout.objects.get(id=pk)
        except Payout.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        audit_logs = payout.audit_logs.all()
        page = self.paginate_queryset(audit_logs)
        if page is not None:
            serializer = PayoutAuditLogSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = PayoutAuditLogSerializer(audit_logs, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Retry a failed payout",
        description="Retry a failed payout. Payout must be in FAILED status and not archived.",
        request=None,
        responses={200: OpenApiTypes.OBJECT},
        examples=[
            OpenApiExample(
                "Retry Success",
                value={"status": "Payout retry triggered"},
                response_only=True,
                status_codes=["200"],
            )
        ],
    )
    @action(detail=True, methods=["post"])
    def retry(self, request: Request, pk: int | None = None) -> Response:
        # Use get_payout_detail to ensure record exists and is not archived
        payout = get_payout_detail(payout_id=pk)
        if not payout:
            return Response({"detail": "Not found or archived."}, status=status.HTTP_404_NOT_FOUND)

        try:
            request_id = getattr(request, "request_id", None)
            payout_retry(
                payout_id=pk,
                request=request,
                request_id=request_id,
            )
            return Response({"status": "Payout retry triggered"}, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Get payout statistics (cached)",
        description="Get aggregate statistics for all payouts. Results are cached for 15 minutes.",
        responses={200: OpenApiTypes.OBJECT},
        examples=[
            OpenApiExample(
                "Stats Response",
                response_only=True,
                status_codes=["200"],
                value={
                    "total": 150,
                    "by_status": {
                        "PENDING": 5,
                        "PROCESSING": 2,
                        "COMPLETED": 140,
                        "FAILED": 3,
                    },
                    "by_currency": {
                        "USD": {"count": 100, "total": 50000.00},
                        "KZT": {"count": 50, "total": 25000000.00},
                    },
                },
            )
        ],
    )
    @action(detail=False, methods=["get"])
    def stats(self, request: Request) -> Response:
        cache_key = "payouts:stats"
        stats = cache.get(cache_key)

        if not stats:
            stats = get_payout_stats()
            cache.set(cache_key, stats, timeout=900)  # 15 min

        return Response(stats)
