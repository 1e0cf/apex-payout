from prometheus_client import Counter, Gauge, Histogram

# Counter metrics
payout_created_total = Counter(
    "payout_created_total", "Total number of created payouts", ["currency"]
)
payout_completed_total = Counter(
    "payout_completed_total", "Total number of completed payouts", ["currency"]
)
payout_failed_total = Counter("payout_failed_total", "Total number of failed payouts", ["currency"])
webhook_sent_total = Counter("webhook_sent_total", "Total number of sent webhooks", ["status_code"])

# Histogram metrics
payout_processing_duration_seconds = Histogram(
    "payout_processing_duration_seconds",
    "Time spent processing payout",
    buckets=[1, 5, 10, 30, 60, 300],
)

# Gauge metrics
payout_pending_count = Gauge("payout_pending_count", "Current number of pending payouts")
payout_processing_count = Gauge("payout_processing_count", "Current number of processing payouts")
