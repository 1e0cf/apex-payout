from decouple import config

CORS_ALLOWED_ORIGINS = [
    origin for origin in config("CORS_ALLOWED_ORIGINS", default="").split(",") if origin
]
if not CORS_ALLOWED_ORIGINS:
    # Allow all origins in debug mode if not set
    DEBUG = config("DEBUG", default=False, cast=bool)
    CORS_ALLOW_ALL_ORIGINS = DEBUG
