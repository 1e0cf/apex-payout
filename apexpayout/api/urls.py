from django.urls import include, path
from drf_spectacular.views import (
    SpectacularJSONAPIView,
    SpectacularRedocView,
)

from .views import health_view

urlpatterns = [
    path("health/", health_view),
    path("payouts/", include("apexpayout.payouts.urls")),
    path("docs/openapi.json", SpectacularJSONAPIView.as_view(), name="openapi-json"),
    path("docs/", SpectacularRedocView.as_view(url_name="openapi-json"), name="redoc"),
]
