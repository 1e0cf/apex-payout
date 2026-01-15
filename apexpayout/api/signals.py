import uuid

import structlog
from django.dispatch import receiver
from django_structlog import signals

# Sentry check
try:
    import sentry_sdk

    SENTRY_AVAILABLE: bool = True
except ImportError:
    SENTRY_AVAILABLE: bool = False


@receiver(signals.bind_extra_request_metadata)
def bind_request_id_to_sentry(request, logger, **kwargs):
    """
    Bind request_id to Sentry if available.
    """
    # Get current context from structlog
    # Note: request_id may already be set by django_structlog.middleware
    if not hasattr(request, "request_id"):
        # If structlog hasn't set it yet, try to get from header or generate
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.request_id = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id)
    else:
        request_id = request.request_id

    # If Sentry is active, send tag
    if SENTRY_AVAILABLE and sentry_sdk.Hub.current.client:
        sentry_sdk.set_tag("request_id", request_id)


@receiver(signals.bind_extra_request_finished_metadata)
def add_request_id_to_response_header(response, logger, **kwargs):
    """
    Add request_id to response header for client debugging.
    """
    # Get ID from structlog context
    context = structlog.contextvars.get_merged_contextvars(logger)
    request_id = context.get("request_id")

    if request_id:
        # Django Rest Framework Response wrapper, works with raw response
        if hasattr(response, "__setitem__"):
            response["X-Request-ID"] = request_id
