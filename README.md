# Venuefinder Mini-Project

Mini venue-finding application for a B2B event venue workflow. Users can browse and filter venues, search with natural language through an async OpenAI/Celery pipeline, and shortlist venues. When a shortlist reaches three venues, a background task generates a summary email and logs it to the Celery worker console.

## Required Stack

- Backend: Django + Django REST Framework
- Database: Postgres
- Async: Celery with Redis as broker/result backend
- AI: OpenAI API
- Frontend: React + Tailwind
- Local orchestration: Docker Compose

## Project Structure

```text
venuefinder/
  backend/
  frontend/
  docker-compose.yml
  .env.example
  README.md
```

## Environment

Create a local `.env` file:

```bash
cp .env.example .env
```

Important variables:

```text
DATABASE_URL=postgres://venuefinder:venuefinder@db:5432/venuefinder
REDIS_URL=redis://redis:6379/0
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
DJANGO_SECRET_KEY=change-me
```

For local host access, Postgres is exposed on `localhost:5433` and Redis on `localhost:6380`.

## Setup

```bash
cp .env.example .env
# Add OPENAI_API_KEY to .env when available.
docker compose up --build -d
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_venues
```

If you add or change `OPENAI_API_KEY` after containers are already running, recreate the backend and Celery containers so they receive the updated environment:

```bash
docker compose up -d --force-recreate backend celery
```

Open the app:

```text
Frontend:         http://localhost:5173
Backend API root: http://localhost:8000/api/
Example GET:      http://localhost:8000/api/venues/
```

Optional: Django admin is available at `http://localhost:8000/admin/` for inspecting records during development, but it is not required to use the app. It requires a superuser account:

```bash
docker compose exec backend python manage.py createsuperuser
```

The seed command creates 22 sample venues and a demo user:

```text
username: demo
password: demo12345
```

## Running Tests

```bash
docker compose exec backend python manage.py test
```

The included backend test verifies that the shortlist summary Celery task is queued once when a user reaches three shortlisted venues, and is not queued again when they add a fourth venue.

## API Summary

Authentication:

```http
POST /api/auth/token/
```

Venues:

```http
GET    /api/venues/
GET    /api/venues/{id}/
POST   /api/venues/{id}/shortlist/
DELETE /api/venues/{id}/shortlist/
GET    /api/shortlist/
```

Venue filters:

```text
city
min_capacity
max_capacity
max_price
page
```

AI search:

```http
POST /api/venues/search/
GET  /api/venues/search/{job_id}/
```

`POST /api/venues/search/` returns `202 Accepted` with a `job_id`. The frontend polls the status endpoint until the job is `pending`, `complete`, or `failed`.

## Authentication Decision

The API uses DRF token authentication because it is simple, explicit, and works well for a React frontend without adding JWT complexity for this small take-home. Session authentication is also enabled so the DRF browsable API remains convenient during development.

Get a token:

```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -d "username=demo" \
  -d "password=demo12345"
```

Use it:

```bash
curl -H "Authorization: Token <token>" http://localhost:8000/api/shortlist/
```

## AI Architecture Decision

AI venue search uses structured prompting over the seeded venue list. The Celery task fetches real venues from Postgres, sends OpenAI a compact list of IDs and venue attributes, and asks for JSON containing only `venue_id` plus an explanation.

Returned IDs are validated against the database before results are saved. Invalid or invented venue IDs are dropped, so the API only returns real venues.

This approach is intentionally simple for the take-home dataset. For production, I would move to embeddings with `pgvector` for candidate retrieval, then optionally rerank a small candidate set with an LLM for better cost and latency.

## Async Design

Celery is configured in `backend/config/celery.py` and loaded from `backend/config/__init__.py`. Docker Compose runs the worker with:

```bash
celery -A config worker -l info
```

Redis is the broker/result backend:

```text
redis://redis:6379/0
```

OpenAI work is never performed in the request/response cycle. The API creates a `SearchJob`, enqueues a Celery task, and returns immediately.

## Shortlist Summary Idempotency

Rule: generate the shortlist summary only the first time a user reaches three shortlisted venues.

Implementation: `ShortlistSummary` is a one-to-one model with the user. When a user adds a venue, the API checks the shortlist count. At three or more venues, it calls `get_or_create`. If the summary row is newly created, the Celery task is enqueued. Adding a fourth, fifth, or sixth venue does not enqueue another summary.

The summary task logs email content to the Celery worker console. In production this would call a real email provider such as SendGrid, SES, or Postmark.

## Failure Handling

- Invalid filters return `400 Bad Request`.
- Empty venue results return `200 OK` with `count: 0`.
- Unauthenticated shortlist requests return `401 Unauthorized`.
- Double-shortlisting returns `200 OK` and does not duplicate rows.
- Removing a venue not in the shortlist returns `404 Not Found`.
- Missing venues/search jobs return `404 Not Found`.
- OpenAI failures and timeouts mark the `SearchJob` as `failed` and return a user-friendly polling response:

```json
{
  "status": "failed",
  "error": "AI search failed. Please try again."
}
```

## Frontend

The React + Tailwind frontend includes:

- Login form with documented demo credentials
- Basic venue filters
- Paginated venue cards
- Shortlist toggles
- Shortlist tab
- AI search input
- Loading, error, and empty states
- Polling for async AI search jobs

## Production Improvements

- Use `pgvector` embeddings for venue retrieval at larger scale.
- Add rate limiting for AI search endpoints.
- Add retry/backoff policies and dead-letter handling for Celery failures.
- Replace console email logging with SendGrid, SES, or Postmark.
- Add stronger auth flows, registration, password reset, and role-based permissions.
- Add observability: structured logs, request IDs, metrics, and task monitoring.
- Add more tests for API filters, OpenAI parsing, auth, and frontend behavior.
- Harden Docker images for non-root workers and production static serving.

## Cut For Time

- Full production email integration.
- Embeddings/vector search.
- Comprehensive test coverage.
- Admin polish and custom user management.
- Deployment/hosting configuration.
- Advanced frontend design polish.
