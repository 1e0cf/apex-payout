import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.django.base")

try:
    from apexpayout.payouts.tracing import setup_tracing

    setup_tracing()
except ImportError:
    pass

application = get_wsgi_application()
