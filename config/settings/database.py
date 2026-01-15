import dj_database_url
from decouple import config

DATABASES = {
    "default": dj_database_url.config(
        default=config(
            "DATABASE_URL",
            default="postgres://payout_user:payout_password@localhost:5432/payout_db",
        ),
        conn_max_age=600,
    )
}

# Use prometheus wrapper for DB
if "ENGINE" in DATABASES["default"] and "postgres" in DATABASES["default"]["ENGINE"]:
    DATABASES["default"]["ENGINE"] = "django_prometheus.db.backends.postgresql"
