from types import SimpleNamespace

from django.test import SimpleTestCase
from django.urls import resolve, reverse
from rest_framework.exceptions import ValidationError

from apps.reservations.permissions import IsCustomer
from apps.reservations.serializers import ReservationCreateSerializer
from apps.reservations.views import ReservationDetailView, ReservationListCreateView


class ReservationUrlTests(SimpleTestCase):
    def test_reservation_routes_resolve(self):
        cases = [
            ("reservation-list", "/api/v1/reservations/", None, ReservationListCreateView),
            (
                "reservation-detail",
                "/api/v1/reservations/6/",
                {"pk": 6},
                ReservationDetailView,
            ),
        ]
        for name, expected_path, kwargs, expected_view in cases:
            path = reverse(name, kwargs=kwargs)
            self.assertEqual(path, expected_path)
            self.assertIs(resolve(path).func.view_class, expected_view)


class ReservationInputTests(SimpleTestCase):
    def test_duplicate_seat_ids_are_rejected(self):
        serializer = ReservationCreateSerializer(
            data={"event_seat_ids": [4, 4]}
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("event_seat_ids", serializer.errors)

    def test_more_than_eight_seats_are_rejected(self):
        serializer = ReservationCreateSerializer(
            data={"event_seat_ids": list(range(1, 10))}
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("event_seat_ids", serializer.errors)


class IsCustomerTests(SimpleTestCase):
    def test_only_customer_role_is_allowed(self):
        request = SimpleNamespace(
            user=SimpleNamespace(
                is_authenticated=True,
                role=SimpleNamespace(name="CUSTOMER"),
            )
        )
        self.assertTrue(IsCustomer().has_permission(request, None))

    def test_anonymous_user_is_denied(self):
        request = SimpleNamespace(user=SimpleNamespace(is_authenticated=False))
        self.assertFalse(IsCustomer().has_permission(request, None))
