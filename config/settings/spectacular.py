SPECTACULAR_SETTINGS = {
    "TITLE": "ApexPayout API",
    "DESCRIPTION": """
# ApexPayout API Documentation

A robust payment processing system for managing payout requests with asynchronous task processing.

## Key Features

- **Payout Management**: Create, track, and manage payout requests
- **Async Processing**: Tasks processed via Celery with retry logic
- **Audit Trail**: Complete history of all status changes and actions
- **Idempotency**: Safe retry mechanisms for all create operations
- **Webhook Support**: Automatic notifications on payout completion/failure

## Workflow

1. **Create Payout** → `POST /api/payouts/payouts/`
2. **Process Async** → Celery handles bank API communication
3. **Track Status** → `GET /api/payouts/payouts/{id}/`
4. **View Audit** → `GET /api/payouts/payouts/{id}/audit/`
5. **Retry Failed** → `POST /api/payouts/payouts/{id}/retry/`

## Authentication

This API uses standard Django REST Framework authentication. Include your auth token in headers:
`Authorization: Token <your_token>`

## Rate Limits

- Anonymous: 100 requests/hour
- Authenticated: 1000 requests/hour
- Payout creation: 10 requests/minute (per user)

## Status States

`PENDING` → `PROCESSING` → `COMPLETED` (or `FAILED`)

## Idempotency

All `POST` requests accept an `X-Idempotency-Key` header for safe retries.
""",
    "VERSION": "1.0.0",
    "FORMAT": "openapispecification",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "COMPONENT_NO_READ_ONLY_REQUIRED": True,
    "SCHEMA_PATH_PREFIX": "/api/docs/",
    "ENUM_NAME_OVERRIDES": {},
    "TAGS": [
        {"name": "payouts", "description": "Payout management operations"},
    ],
}
