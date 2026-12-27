from datetime import date
from types import SimpleNamespace

from django.test import SimpleTestCase
from django.urls import resolve, reverse
from rest_framework.exceptions import ValidationError

from apps.events.permissions import IsCustomer
from apps.events.services import parse_event_filters
from apps.events.views import (
    EventCategoryListView,
    EventDetailView,
    EventListView,
    RecommendedEventListView,
)


class EventDiscoveryUrlTests(SimpleTestCase):
    def test_discovery_endpoints_resolve(self):
        cases = [
            ("event-categories", "/api/v1/event-categories/", EventCategoryListView),
            ("event-list", "/api/v1/events/", EventListView),
            ("event-detail", "/api/v1/events/42/", EventDetailView),
            (
                "event-recommended",
                "/api/v1/events/recommended/",
                RecommendedEventListView,
            ),
        ]

        for name, expected_path, expected_view in cases:
            kwargs = {"pk": 42} if name == "event-detail" else None
            path = reverse(name, kwargs=kwargs)
            self.assertEqual(path, expected_path)
            self.assertIs(resolve(path).func.view_class, expected_view)


class EventDiscoveryFilterTests(SimpleTestCase):
    def test_parses_supported_search_filters(self):
        filters = parse_event_filters(
            {
                "title": " jazz ",
                "category": "Music",
                "city": "London",
                "date": "2026-12-25",
            }
        )
        self.assertEqual(
            filters,
            {
                "title": "jazz",
                "category": "Music",
                "city": "London",
                "event_date": date(2026, 12, 25),
            },
        )

    def test_rejects_invalid_date_filter(self):
        with self.assertRaises(ValidationError):
            parse_event_filters({"date": "25-12-2026"})


class IsCustomerTests(SimpleTestCase):
    def test_only_customers_are_allowed(self):
        permission = IsCustomer()
        for role_name, expected in (
            ("CUSTOMER", True),
            ("ORGANISER", False),
            ("ADMIN", False),
        ):
            request = SimpleNamespace(
                user=SimpleNamespace(
                    is_authenticated=True,
                    role=SimpleNamespace(name=role_name),
                )
            )
            self.assertEqual(permission.has_permission(request, None), expected)

    def test_anonymous_user_is_denied(self):
        request = SimpleNamespace(
            user=SimpleNamespace(is_authenticated=False)
        )
        self.assertFalse(IsCustomer().has_permission(request, None))
