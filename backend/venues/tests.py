from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import Shortlist, ShortlistSummary, Venue


class ShortlistSummaryTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="tester",
            password="password123",
        )
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        self.venues = [
            Venue.objects.create(
                name=f"Venue {index}",
                city="London",
                capacity=50 + index,
                price_per_day=Decimal("1000.00"),
                description="A test venue.",
                amenities=["wifi", "av"],
            )
            for index in range(1, 5)
        ]

    @patch("venues.views.generate_shortlist_summary.delay")
    def test_summary_task_triggers_once_when_threshold_is_crossed(self, delay):
        for venue in self.venues[:3]:
            response = self.client.post(f"/api/venues/{venue.id}/shortlist/")
            self.assertEqual(response.status_code, 201)

        self.assertEqual(Shortlist.objects.filter(user=self.user).count(), 3)
        self.assertEqual(ShortlistSummary.objects.filter(user=self.user).count(), 1)
        delay.assert_called_once_with(self.user.id)

        response = self.client.post(f"/api/venues/{self.venues[3].id}/shortlist/")
        self.assertEqual(response.status_code, 201)

        self.assertEqual(Shortlist.objects.filter(user=self.user).count(), 4)
        self.assertEqual(ShortlistSummary.objects.filter(user=self.user).count(), 1)
        delay.assert_called_once_with(self.user.id)
