class PayoutError(Exception):
    """Base exception for payout processing."""

    pass


class TemporaryError(PayoutError):
    """Errors that can be retried (e.g. network timeout)."""

    pass


class PermanentError(PayoutError):
    """Errors that should not be retried (e.g. invalid recipient)."""

    pass
