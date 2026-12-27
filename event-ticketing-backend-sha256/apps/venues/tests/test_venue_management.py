from types import SimpleNamespace

from django.test import SimpleTestCase
from django.urls import resolve, reverse

from apps.venues.permissions import IsVenueManager
from apps.venues.views import (
    SectionSeatBulkCreateView,
    VenueDetailView,
    VenueListCreateView,
    VenueSeatDetailView,
    VenueSeatLayoutView,
    VenueSectionListCreateView,
)


class VenueUrlTests(SimpleTestCase):
    def test_venue_routes_resolve(self):
        cases = [
            ("venue-list", "/api/v1/venues/", None, VenueListCreateView),
            ("venue-detail", "/api/v1/venues/7/", {"pk": 7}, VenueDetailView),
            (
                "venue-sections",
                "/api/v1/venues/7/sections/",
                {"venue_id": 7},
                VenueSectionListCreateView,
            ),
            (
                "section-seats-bulk",
                "/api/v1/sections/9/seats/bulk/",
                {"section_id": 9},
                SectionSeatBulkCreateView,
            ),
            (
                "venue-seat-layout",
                "/api/v1/venues/7/seat-layout/",
                {"pk": 7},
                VenueSeatLayoutView,
            ),
            (
                "venue-seat-detail",
                "/api/v1/seats/11/",
                {"pk": 11},
                VenueSeatDetailView,
            ),
        ]
        for name, expected_path, kwargs, expected_view in cases:
            path = reverse(name, kwargs=kwargs)
            self.assertEqual(path, expected_path)
            self.assertIs(resolve(path).func.view_class, expected_view)


class IsVenueManagerTests(SimpleTestCase):
    def test_only_organisers_and_administrators_are_allowed(self):
        permission = IsVenueManager()
        for role_name, expected in (
            ("ORGANISER", True),
            ("ADMIN", True),
            ("CUSTOMER", False),
        ):
            request = SimpleNamespace(
                user=SimpleNamespace(
                    is_authenticated=True,
                    role=SimpleNamespace(name=role_name),
                )
            )
            self.assertEqual(permission.has_permission(request, None), expected)
