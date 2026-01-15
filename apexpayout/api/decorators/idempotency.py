"""
Decorators for marking views that require idempotency.

Usage:
    from apexpayout.api.decorators.idempotency import idempotent, idempotent_optional

    class PayoutViewSet(viewsets.ModelViewSet):
        @idempotent
        def create(self, request):
            ...

        @idempotent_optional
        def update(self, request):
            ...
"""

from collections.abc import Callable
from typing import Any


def idempotent(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Marks a view method to require idempotency handling.

    The view MUST receive an 'X-Idempotency-Key' header.
    Requests without the header will return 400 Bad Request.

    Example:
        @idempotent
        def create(self, request):
            # Will automatically handle idempotency
            return super().create(request)
    """
    view_func._idempotent = True  # type: ignore[attr-defined]
    return view_func


def idempotent_optional(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Marks a view method for optional idempotency.

    The view will use idempotency if 'X-Idempotency-Key' header is provided.
    Without the header, behaves normally.

    Example:
        @idempotent_optional
        def update(self, request):
            # Will use idempotency if key provided
            return super().update(request)
    """
    view_func._idempotent = True  # type: ignore[attr-defined]
    view_func._idempotent_optional = True  # type: ignore[attr-defined]
    return view_func
