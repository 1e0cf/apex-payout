import sentry_sdk
from decouple import config
from sentry_sdk.integrations.django import DjangoIntegration

SENTRY_DSN = config("SENTRY_DSN", default=None)

# Initialize Sentry only if DSN is provided
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        traces_sample_rate=config("SENTRY_TRACES_SAMPLE_RATE", default=1.0, cast=float),
        # If you wish to associate users to errors (assuming you are using
        # django.contrib.auth) you may enable sending PII data.
        send_default_pii=False,
    )
