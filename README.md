# ApexPayout

## Overview

ApexPayout is a robust payout management system designed for fintech applications. This project serves as a comprehensive example of high-quality software engineering, built as a test task for a fintech position and part of a professional portfolio.

The application follows the [HackSoft Django Styleguide](https://github.com/HackSoft/Django-Styleguide) to ensure a clean, service-oriented architecture that scales effectively and remains easy to test. It handles the complete lifecycle of payout requests, ensuring financial integrity, high availability, and strict consistency.

## Tech Stack

- Backend: Python 3.13 / Django 6.0 / Django REST Framework
- Task Queue: Celery / Redis
- Database: PostgreSQL 15 (using psycopg3)
- Package Management: [uv](https://github.com/astral-sh/uv)
- Observability: [Structlog](https://github.com/hynek/structlog) (structured logging) / OpenTelemetry (distributed tracing) / Sentry (error tracking)
- Quality Assurance: [Basedpyright](https://github.com/detachhead/basedpyright) (static typing) / [Ruff](https://github.com/astral-sh/ruff) (linting and formatting)
- Other: [Taskfile](https://github.com/go-task/task) / Docker / Docker Compose

## Development

This section describes how to set up the local development environment and run the application.

### Prerequisites

- Docker and Docker Compose
- Task

### Setup and Running

1. Prepare the environment:
   ```bash
   cp .env.example .env
   # Set a custom SECRET_KEY in the .env file
   ```

2. Build and start the infrastructure (database, redis):
   ```bash
   task build
   task up
   ```

3. Run migrations:
   ```bash
   task migrate
   ```

4. Start all services (web, celery worker, celery beat) with hot-reload:
   ```bash
   task d
   ```

5. Run tests:
   ```bash
   task test
   ```

By default, the application will be accessible at http://localhost:8000 (if no configuration changes were made).

### API Documentation

The system provides interactive documentation for easy exploration of the API:

- ReDoc (Main Docs): http://localhost:8000/api/docs/
- OpenAPI Specification (JSON): http://localhost:8000/api/docs/openapi.json

## Architecture and Key Solutions

### 1. Service/Selector Pattern
The project follows the Service Layer architecture as recommended by the HackSoft styleguide. Business logic is decoupled from Django models and views into specialized "Services" (for write operations) and "Selectors" (for read operations). This ensures high testability and maintainability.

### 2. Financial Reliability and Precision
- Precise Calculations: All financial amounts use DecimalField and the django-money library to avoid floating-point arithmetic issues.
- Atomic Operations: Database transactions are used to guarantee that related operations succeed or fail together.
- Race Condition Protection: The system utilizes PostgreSQL's row-level locking (select_for_update) during status transitions to prevent concurrent updates.

### 3. Header-Based Idempotency
The API supports idempotency through the X-Idempotency-Key header. This is critical for fintech systems where network failures might cause clients to retry requests. The implementation ensures that duplicate requests do not result in duplicate processing.

### 4. State Machine and Audit Logging
- Payout Statuses: Transitions between statuses (PENDING, PROCESSING, COMPLETED, FAILED) are strictly controlled by a state machine logic.
- Audit Log: Every status change and significant action is recorded in a PayoutAuditLog table, providing a reliable audit trail for every transaction.

### 5. Asynchronous Processing and Resilience
- Celery Integration: Payout processing is offloaded to background workers with exponential backoff retries.
- Recovery Tasks: Periodic tasks are configured to identify and recover "stuck" payouts (e.g., tasks that remained in the PROCESSING state due to a worker crash).

### 6. Docker Strategy
The project uses Alpine-based Docker images for local development to ensure lightweight containers and fast build times. For production environments, Debian-based images (like python-slim) are recommended due to better performance characteristics (glibc vs musl) and more predictable behavior with complex Python extensions.

### 7. Local Environment Optimizations
The Docker Compose configuration includes several optimizations for development:
- PostgreSQL: Tuned memory settings (shared_buffers, work_mem) for local resource efficiency.
- Redis: Configured with LRU eviction and memory limits.
- Celery: Optimized with concurrency settings and watchmedo for automatic code reloading.

### 8. Modern Tooling
Instead of traditional tools like Black or Mypy, this project utilizes Ruff and Basedpyright. This stack provides significantly faster execution and more advanced type checking, representing the current industry standard for modern Python development.

## Extended Scope and Future Production Readiness

This project demonstrates a production-grade approach to a test task. While the current implementation is comprehensive, the following enhancements would be applied in a full-scale commercial environment (omitted here due to time constraints for a test assignment):

### 1. Advanced Production Runtime
A full production setup would include a dedicated Docker configuration using [Caddy](https://github.com/caddyserver/caddy) as a high-performance reverse proxy with automatic SSL termination and Gunicorn configured for ASGI to handle asynchronous requests efficiently.

### 2. Full-Scale Kubernetes Deployment
The application is designed to be cloud-native. A production-ready environment would involve:
- Deployment of a Kubernetes cluster (using [kind](https://github.com/kubernetes-sigs/kind) for local simulation or managed services like EKS/GKE).
- A specialized observability stack featuring [Grafana](https://github.com/grafana/grafana), [Loki](https://github.com/grafana/loki) for logs, [VictoriaMetrics](https://github.com/VictoriaMetrics/VictoriaMetrics) for metrics, and [Vector](https://github.com/vectordotdev/vector) for ETL log processing and metrics collection from K8s pods.
- Deployment of [VictoriaMetrics Collector](https://github.com/VictoriaMetrics/vmagent) specifically for K8s cluster metrics.
- Utilization of industry-standard dashboards: [Kubernetes Dashboard](https://grafana.com/grafana/dashboards/15661-k8s-dashboard-en-20250125/) and [Node Exporter Full](https://grafana.com/grafana/dashboards/1860-node-exporter-full/).

### 3. CI/CD and GitOps
To achieve zero-downtime deployments and consistent environments:
- Implementation of a [Helm](https://github.com/helm/helm) chart for the `apex-payout` application to manage Kubernetes resources.
- Automated continuous delivery (CD) using [ArgoCD](https://github.com/argoproj/argo-cd) following GitOps principles.
