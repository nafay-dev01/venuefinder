import json

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from openai import APIConnectionError, APIError, APITimeoutError, OpenAI

from .models import SearchJob, Shortlist, Venue


@shared_task
def debug_task(message="Celery is working"):
    return message


@shared_task
def generate_shortlist_summary(user_id):
    User = get_user_model()
    user = User.objects.get(id=user_id)
    shortlist_items = (
        Shortlist.objects.filter(user=user)
        .select_related("venue")
        .order_by("created_at")
    )
    lines = [
        f"Shortlist summary for {user.username}",
        "",
        "Venues:",
    ]
    for item in shortlist_items:
        venue = item.venue
        lines.append(
            f"- {venue.name} | {venue.city} | {venue.price_per_day} per day"
        )

    email_content = "\n".join(lines)
    print(email_content)
    return email_content


@shared_task
def run_ai_venue_search(search_job_id):
    search_job = SearchJob.objects.get(id=search_job_id)

    try:
        if not settings.OPENAI_API_KEY:
            search_job.status = SearchJob.Status.FAILED
            search_job.results = []
            search_job.error = "AI search failed. Please try again."
            search_job.save(update_fields=["status", "results", "error", "updated_at"])
            return search_job_id

        venue_lookup = {
            venue.id: venue
            for venue in Venue.objects.all().order_by("city", "name")
        }
        if not venue_lookup:
            search_job.status = SearchJob.Status.COMPLETE
            search_job.results = []
            search_job.error = ""
            search_job.save(update_fields=["status", "results", "error", "updated_at"])
            return search_job_id

        raw_results = _ask_openai_for_venue_matches(
            query=search_job.query,
            venues=list(venue_lookup.values()),
        )
        search_job.results = _validate_ai_results(raw_results, venue_lookup)
        search_job.status = SearchJob.Status.COMPLETE
        search_job.error = ""
        search_job.save(update_fields=["status", "results", "error", "updated_at"])
    except (APIConnectionError, APIError, APITimeoutError, TimeoutError) as exc:
        search_job.status = SearchJob.Status.FAILED
        search_job.results = []
        search_job.error = "AI search failed. Please try again."
        search_job.save(update_fields=["status", "results", "error", "updated_at"])
        return search_job_id
    except Exception as exc:
        search_job.status = SearchJob.Status.FAILED
        search_job.results = []
        search_job.error = "AI search failed. Please try again."
        search_job.save(update_fields=["status", "results", "error", "updated_at"])
        raise exc

    return search_job_id


def _ask_openai_for_venue_matches(query, venues):
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    venue_payload = [
        {
            "id": venue.id,
            "name": venue.name,
            "city": venue.city,
            "capacity": venue.capacity,
            "price_per_day": str(venue.price_per_day),
            "description": venue.description,
            "amenities": venue.amenities,
        }
        for venue in venues
    ]

    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You match event venue search queries to real venues. "
                    "Return JSON only. Use only venue IDs from the provided list. "
                    "Never invent venues or IDs. Return at most 5 strong matches."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "query": query,
                        "venues": venue_payload,
                        "required_response_shape": {
                            "results": [
                                {
                                    "venue_id": "integer ID from venues",
                                    "explanation": "short reason this real venue matches",
                                }
                            ]
                        },
                    }
                ),
            },
        ],
        temperature=0.2,
        timeout=30,
    )
    content = response.choices[0].message.content
    parsed = json.loads(content)
    return parsed.get("results", [])


def _validate_ai_results(raw_results, venue_lookup):
    validated_results = []
    seen_ids = set()

    for result in raw_results:
        try:
            venue_id = int(result.get("venue_id"))
        except (TypeError, ValueError):
            continue

        if venue_id in seen_ids or venue_id not in venue_lookup:
            continue

        explanation = str(result.get("explanation", "")).strip()
        if not explanation:
            explanation = "This venue matches the search criteria."

        validated_results.append(
            {
                "venue_id": venue_id,
                "explanation": explanation[:500],
            }
        )
        seen_ids.add(venue_id)

        if len(validated_results) >= 5:
            break

    return validated_results
