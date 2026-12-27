from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.bookings.pricing import build_price_quote
from apps.events.models import Event


class BuildPriceQuoteTests(SimpleTestCase):
    def test_loads_event_from_reservation_event_id(self):
        now = timezone.now()
        reservation = SimpleNamespace(
            event_id=12,
            status="ACTIVE",
            expires_at=now + timedelta(minutes=10),
        )
        event = SimpleNamespace(
            status="DRAFT",
            start_datetime=now + timedelta(days=1),
            booking_start=now - timedelta(days=1),
            booking_end=now + timedelta(days=1),
        )
        reservations = Mock()

        with (
            patch(
                "apps.bookings.pricing.Reservation.objects.all",
                return_value=reservations,
            ),
            patch(
                "apps.bookings.pricing.get_object_or_404",
                side_effect=[reservation, event],
            ) as get_object,
        ):
            with self.assertRaises(ValidationError):
                build_price_quote(
                    customer_id=3,
                    reservation_id=7,
                    now=now,
                )

        reservations.select_related.assert_not_called()
        self.assertEqual(get_object.call_args_list[1], call(Event, pk=12))
