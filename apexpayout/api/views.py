from django.http import JsonResponse
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view


@extend_schema(
    summary="Health check",
    description="Simple health check endpoint for monitoring. Not included in API documentation.",
    exclude=True,
)
@api_view(["GET"])
def health_view(request):
    """Health check endpoint for monitoring."""
    return JsonResponse({"status": "ok"})
