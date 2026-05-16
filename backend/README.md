# Backend

Django + Django REST Framework backend for Venuefinder.

## Local Container Commands

```bash
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py test
```

The backend connects to Postgres through `DATABASE_URL` and Celery connects to Redis through `REDIS_URL`.

