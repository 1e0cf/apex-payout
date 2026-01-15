"""
Global Idempotency Middleware for API endpoints.

Usage:
    @idempotent  # Add decorator to view methods that need idempotency
    def create(self, request):
        ...

The middleware will automatically handle idempotent requests for decorated views.
"""

from collections.abc import Callable
from typing import Any

from django.core.cache import cache
from django.http import HttpRequest, JsonResponse
from rest_framework import status


from collections.abc import Callable
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest, JsonResponse
from django.urls import resolve
from rest_framework import status


class IdempotencyMiddleware:
    """
    Middleware for selective idempotency based on view decorators.

    Key features:
    - Works with @idempotent decorator
    - Uses Redis cache for storage
    - Prevents race conditions with locks
    - Caches successful responses (200, 201, 202, 204)
    """

    get_response: Callable[[HttpRequest], Any]

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> Any:
        # Check if this request needs idempotency handling
        view_func = self._get_view_function(request)

        if not self._needs_idempotency(request, view_func):
            return self.get_response(request)

        header_name = getattr(settings, "IDEMPOTENCY_HEADER", "X-Idempotency-Key")
        idempotency_key = request.headers.get(header_name)

        # If optional and no key provided, skip processing
        if not idempotency_key:
            if self._is_required(view_func):
                return JsonResponse(
                    {"error": f"{header_name} header required for this operation"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return self.get_response(request)

        return self._process_request(request, idempotency_key)

    def _get_view_function(self, request: HttpRequest) -> Callable[..., Any] | None:
        """Get the view function from request by resolving it."""
        try:
            resolver_match = resolve(request.path_info)
            view_func = resolver_match.func

            # For DRF ViewSets, we need the actual action method
            if hasattr(view_func, "cls") and hasattr(view_func, "actions"):
                method = request.method.lower()
                action_name = view_func.actions.get(method)
                if action_name:
                    return getattr(view_func.cls, action_name, view_func)
            return view_func
        except Exception:
            return None

    def _needs_idempotency(
        self, request: HttpRequest, view_func: Callable[..., Any] | None
    ) -> bool:
        """Check if this request should be handled by idempotency middleware."""
        # Only handle POST/PUT/PATCH
        if request.method not in ["POST", "PUT", "PATCH"]:
            return False

        if view_func and (
            hasattr(view_func, "_idempotent") or hasattr(view_func, "_idempotent_optional")
        ):
            return True

        return False

    def _is_required(self, view_func: Callable[..., Any] | None) -> bool:
        """Check if idempotency key is required (not optional)."""
        if (
            view_func
            and hasattr(view_func, "_idempotent")
            and not hasattr(view_func, "_idempotent_optional")
        ):
            return True

        return False

    def _process_request(self, request: HttpRequest, idempotency_key: str) -> JsonResponse | Any:
        """Main idempotent processing logic."""
        # Generate cache key with method, path, and user key
        cache_key = f"idem:{request.method}:{request.path}:{idempotency_key}"

        # Check cache first
        cached_data = cache.get(cache_key)
        if cached_data:
            return JsonResponse(cached_data["data"], status=cached_data["status"])

        # Acquire lock to prevent concurrent processing
        lock_key = f"lock:{cache_key}"
        acquired = cache.add(lock_key, "1", timeout=10)
        if not acquired:
            return JsonResponse(
                {"error": "Request is being processed"}, status=status.HTTP_423_LOCKED
            )

        # Store metadata in request for view
        request._idempotency_key = idempotency_key  # type: ignore[attr-defined]
        request._idempotency_cache_key = cache_key  # type: ignore[attr-defined]
        request._idempotency_lock_key = lock_key  # type: ignore[attr-defined]

        # Process the actual request
        response = self.get_response(request)

        # Cache successful responses
        if hasattr(response, "status_code") and response.status_code in [200, 201, 202, 204]:
            data = getattr(response, "data", None)
            if data is not None:
                cache.set(
                    cache_key,
                    {
                        "data": data,
                        "status": response.status_code,
                        "idempotency_key": idempotency_key,
                    },
                    timeout=86400,  # 24 hours
                )

        # Release lock
        cache.delete(lock_key)
        return response
