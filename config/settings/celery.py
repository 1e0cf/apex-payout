from decouple import config

# Celery Configuration
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")

# --- RESULT BACKEND CONFIGURATION ---
# Store results in Django database for persistent history and admin interface
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="django-db")

# Enable extended result storage to track all task metadata
CELERY_RESULT_EXTENDED = True

# Keep results for 7 days in Redis cache for fast access
CELERY_RESULT_EXPIRES = 60 * 60 * 24 * 7  # 7 days

# Use default Django cache (Redis) for fast result access
CELERY_CACHE_BACKEND = "default"

# --- SERIALIZATION ---
CELERY_ACCEPT_CONTENT = ["json", "pickle"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"

# --- TIMEZONE ---
CELERY_TIMEZONE = "UTC"
CELERY_ENABLE_UTC = True

# --- BEAT SCHEDULER ---
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# --- DURABILITY SETTINGS ---
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # For long-running tasks like payouts

# --- TRACKING ---
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_SEND_SENT_EVENT = True

# --- RESULT STORAGE STRATEGY ---
# Results are stored in BOTH places:
# 1. Redis cache (fast access via CELERY_CACHE_BACKEND)
# 2. Django DB table django_celery_results_taskresult (persistent)
#
# Benefits:
# - Fast: Recent results cached in Redis
# - Persistent: All results saved to DB for history/analytics
# - Access: Query via ORM or Django admin
# - Recovery: Can restore from DB if Redis fails
