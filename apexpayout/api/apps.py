from django.apps import AppConfig


class ApiConfig(AppConfig):
    default_auto_field: str = "django.db.models.BigAutoField"
    name: str = "apexpayout.api"

    def ready(self) -> None:
        import apexpayout.api.signals  # noqa: F401
