from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from venues.models import Venue


SAMPLE_VENUES = [
    {
        "name": "Soho Works Loft",
        "city": "London",
        "capacity": 80,
        "price_per_day": "1800.00",
        "description": "Modern central London loft for product launches, workshops, and investor events.",
        "amenities": ["wifi", "av", "catering", "breakout rooms"],
    },
    {
        "name": "Canary Wharf Forum",
        "city": "London",
        "capacity": 220,
        "price_per_day": "4200.00",
        "description": "Corporate conference venue with river views, stage lighting, and full AV support.",
        "amenities": ["wifi", "av", "stage", "catering", "parking"],
    },
    {
        "name": "Shoreditch Studio Hall",
        "city": "London",
        "capacity": 120,
        "price_per_day": "2600.00",
        "description": "Creative studio space suited to offsites, brand activations, and panel sessions.",
        "amenities": ["wifi", "av", "natural light", "catering"],
    },
    {
        "name": "Kensington Garden Rooms",
        "city": "London",
        "capacity": 60,
        "price_per_day": "1500.00",
        "description": "Elegant meeting suite near museums and hotels, ideal for leadership retreats.",
        "amenities": ["wifi", "catering", "private dining", "accessible"],
    },
    {
        "name": "Manchester Exchange Hall",
        "city": "Manchester",
        "capacity": 300,
        "price_per_day": "3500.00",
        "description": "Large city-centre event hall for conferences, expos, and all-hands meetings.",
        "amenities": ["wifi", "av", "stage", "parking", "catering"],
    },
    {
        "name": "Northern Quarter Workshop",
        "city": "Manchester",
        "capacity": 45,
        "price_per_day": "850.00",
        "description": "Intimate workshop space with flexible seating and strong transport links.",
        "amenities": ["wifi", "whiteboards", "coffee", "breakout rooms"],
    },
    {
        "name": "Deansgate Summit Suite",
        "city": "Manchester",
        "capacity": 90,
        "price_per_day": "1700.00",
        "description": "Polished suite for training days, board meetings, and client presentations.",
        "amenities": ["wifi", "av", "catering", "accessible"],
    },
    {
        "name": "Birmingham Canal House",
        "city": "Birmingham",
        "capacity": 110,
        "price_per_day": "1900.00",
        "description": "Waterside venue with relaxed interiors for team offsites and networking events.",
        "amenities": ["wifi", "catering", "outdoor space", "parking"],
    },
    {
        "name": "Digbeth Creative Depot",
        "city": "Birmingham",
        "capacity": 180,
        "price_per_day": "2400.00",
        "description": "Industrial-style event space for launches, hackathons, and community events.",
        "amenities": ["wifi", "av", "stage", "loading access"],
    },
    {
        "name": "Colmore Boardroom",
        "city": "Birmingham",
        "capacity": 35,
        "price_per_day": "700.00",
        "description": "Quiet executive boardroom for interviews, planning sessions, and small workshops.",
        "amenities": ["wifi", "screen", "coffee", "accessible"],
    },
    {
        "name": "Edinburgh Castle View",
        "city": "Edinburgh",
        "capacity": 75,
        "price_per_day": "1650.00",
        "description": "Historic-feel venue with premium views, suited to client dinners and strategy days.",
        "amenities": ["wifi", "catering", "private dining", "av"],
    },
    {
        "name": "Leith Innovation Hub",
        "city": "Edinburgh",
        "capacity": 140,
        "price_per_day": "2200.00",
        "description": "Contemporary hub for tech meetups, demos, and collaborative company offsites.",
        "amenities": ["wifi", "av", "breakout rooms", "catering"],
    },
    {
        "name": "Glasgow Merchant Hall",
        "city": "Glasgow",
        "capacity": 250,
        "price_per_day": "3100.00",
        "description": "Grand hall with flexible production options for conferences and awards nights.",
        "amenities": ["wifi", "av", "stage", "catering", "cloakroom"],
    },
    {
        "name": "Clyde Riverside Rooms",
        "city": "Glasgow",
        "capacity": 70,
        "price_per_day": "1300.00",
        "description": "Bright meeting rooms beside the river for training, workshops, and planning days.",
        "amenities": ["wifi", "screen", "catering", "accessible"],
    },
    {
        "name": "Bristol Harbourside Loft",
        "city": "Bristol",
        "capacity": 95,
        "price_per_day": "1550.00",
        "description": "Relaxed harbourside loft for away days, product reviews, and team socials.",
        "amenities": ["wifi", "av", "catering", "outdoor space"],
    },
    {
        "name": "Clifton Seminar House",
        "city": "Bristol",
        "capacity": 50,
        "price_per_day": "900.00",
        "description": "Calm seminar venue with classroom layout options and nearby boutique hotels.",
        "amenities": ["wifi", "whiteboards", "coffee", "accessible"],
    },
    {
        "name": "Leeds Foundry Space",
        "city": "Leeds",
        "capacity": 130,
        "price_per_day": "2100.00",
        "description": "Flexible event space for sales kickoffs, workshops, and networking receptions.",
        "amenities": ["wifi", "av", "catering", "parking"],
    },
    {
        "name": "Victoria Quarter Suite",
        "city": "Leeds",
        "capacity": 40,
        "price_per_day": "780.00",
        "description": "Premium small meeting suite close to retail, restaurants, and the station.",
        "amenities": ["wifi", "screen", "coffee", "private entrance"],
    },
    {
        "name": "Liverpool Dockside Theatre",
        "city": "Liverpool",
        "capacity": 320,
        "price_per_day": "3800.00",
        "description": "Theatre-style venue with excellent AV for keynotes, panels, and company meetings.",
        "amenities": ["wifi", "av", "stage", "catering", "accessible"],
    },
    {
        "name": "Baltic Triangle Warehouse",
        "city": "Liverpool",
        "capacity": 160,
        "price_per_day": "2300.00",
        "description": "Characterful warehouse for creative launches, team gatherings, and evening events.",
        "amenities": ["wifi", "av", "bar", "loading access"],
    },
    {
        "name": "Cardiff Bay Conference Rooms",
        "city": "Cardiff",
        "capacity": 200,
        "price_per_day": "2800.00",
        "description": "Professional waterfront venue for conferences, workshops, and customer events.",
        "amenities": ["wifi", "av", "catering", "parking", "accessible"],
    },
    {
        "name": "Castle Quarter Workshop",
        "city": "Cardiff",
        "capacity": 55,
        "price_per_day": "820.00",
        "description": "Compact workshop venue with flexible furniture and strong central access.",
        "amenities": ["wifi", "whiteboards", "coffee", "catering"],
    },
]


class Command(BaseCommand):
    help = "Seed the database with sample venues and a demo user."

    def handle(self, *args, **options):
        User = get_user_model()
        user, user_created = User.objects.get_or_create(
            username="demo",
            defaults={"email": "demo@example.com"},
        )
        if user_created:
            user.set_password("demo12345")
            user.save(update_fields=["password"])

        created_count = 0
        updated_count = 0

        for venue_data in SAMPLE_VENUES:
            venue, created = Venue.objects.update_or_create(
                name=venue_data["name"],
                city=venue_data["city"],
                defaults={
                    "capacity": venue_data["capacity"],
                    "price_per_day": Decimal(venue_data["price_per_day"]),
                    "description": venue_data["description"],
                    "amenities": venue_data["amenities"],
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded venues: {created_count} created, {updated_count} updated."
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Demo user ready: username=demo password=demo12345"
            )
        )
