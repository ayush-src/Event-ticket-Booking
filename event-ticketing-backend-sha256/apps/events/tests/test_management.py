from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from django.urls import resolve, reverse
from rest_framework.exceptions import ValidationError

from apps.events.permissions import IsOrganiser
from apps.events.selectors import get_saleable_ticket_category_names
from apps.events.services import parse_seat_suggestion_filters
from apps.events.views import (
    AdminEventCategoryListCreateView,
    EventAvailabilityView,
    EventSeatMapView,
    EventSeatSuggestionsView,
    OrganiserEventSeatListView,
    OrganiserEventCategoryListView,
    OrganiserEventActionView,
    OrganiserEventCancelView,
    OrganiserEventDetailView,
    OrganiserEventListCreateView,
    OrganiserEventPostponeView,
    OrganiserEventSeatUpdateView,
    OrganiserEventStaffDeleteView,
    OrganiserEventStaffListCreateView,
    OrganiserStaffLookupView,
    OrganiserGenerateEventSeatsView,
    OrganiserTicketCategoryDetailView,
    OrganiserTicketCategoryListCreateView,
)
from apps.users.permissions import IsAdministrator


class AddedEventUrlTests(SimpleTestCase):
    def test_added_event_routes_resolve(self):
        cases = [
            (
                "admin-event-categories",
                "/api/v1/admin/event-categories/",
                None,
                AdminEventCategoryListCreateView,
            ),
            (
                "organiser-event-categories",
                "/api/v1/organiser/event-categories/",
                None,
                OrganiserEventCategoryListView,
            ),
            (
                "event-seat-map",
                "/api/v1/events/3/seats/",
                {"event_id": 3},
                EventSeatMapView,
            ),
            (
                "event-availability",
                "/api/v1/events/3/availability/",
                {"event_id": 3},
                EventAvailabilityView,
            ),
            (
                "event-seat-suggestions",
                "/api/v1/events/3/seats/suggestions/",
                {"event_id": 3},
                EventSeatSuggestionsView,
            ),
            (
                "organiser-event-list",
                "/api/v1/organiser/events/",
                None,
                OrganiserEventListCreateView,
            ),
            (
                "organiser-event-detail",
                "/api/v1/organiser/events/3/",
                {"pk": 3},
                OrganiserEventDetailView,
            ),
            (
                "organiser-event-publish",
                "/api/v1/organiser/events/3/publish/",
                {"pk": 3},
                OrganiserEventActionView,
            ),
            (
                "organiser-event-postpone",
                "/api/v1/organiser/events/3/postpone/",
                {"pk": 3},
                OrganiserEventPostponeView,
            ),
            (
                "organiser-event-cancel",
                "/api/v1/organiser/events/3/cancel/",
                {"pk": 3},
                OrganiserEventCancelView,
            ),
            (
                "organiser-event-ticket-categories",
                "/api/v1/organiser/events/3/ticket-categories/",
                {"pk": 3},
                OrganiserTicketCategoryListCreateView,
            ),
            (
                "organiser-event-generate-seats",
                "/api/v1/organiser/events/3/generate-seats/",
                {"pk": 3},
                OrganiserGenerateEventSeatsView,
            ),
            (
                "organiser-event-seats",
                "/api/v1/organiser/events/3/seats/",
                {"pk": 3},
                OrganiserEventSeatListView,
            ),
            (
                "organiser-event-seat-update",
                "/api/v1/organiser/events/3/seats/9/",
                {"pk": 3, "event_seat_id": 9},
                OrganiserEventSeatUpdateView,
            ),
            (
                "organiser-event-staff",
                "/api/v1/organiser/events/3/staff/",
                {"pk": 3},
                OrganiserEventStaffListCreateView,
            ),
            (
                "organiser-staff-lookup",
                "/api/v1/organiser/staff/",
                None,
                OrganiserStaffLookupView,
            ),
            (
                "organiser-event-staff-delete",
                "/api/v1/organiser/events/3/staff/8/",
                {"pk": 3, "staff_id": 8},
                OrganiserEventStaffDeleteView,
            ),
            (
                "organiser-ticket-category-detail",
                "/api/v1/organiser/ticket-categories/12/",
                {"pk": 12},
                OrganiserTicketCategoryDetailView,
            ),
        ]
        for name, expected_path, kwargs, expected_view in cases:
            path = reverse(name, kwargs=kwargs)
            self.assertEqual(path, expected_path)
            self.assertIs(resolve(path).func.view_class, expected_view)


class EventManagementValidationTests(SimpleTestCase):
    @patch("apps.events.selectors.TicketCategory.objects.filter")
    def test_only_active_categories_with_open_sales_are_saleable(self, filter_mock):
        filter_mock.return_value = [
            SimpleNamespace(name="VIP"),
            SimpleNamespace(name="Premium"),
        ]
        now = SimpleNamespace()

        names = get_saleable_ticket_category_names(7, now)

        self.assertEqual(names, {"VIP", "PREMIUM"})
        filter_mock.assert_called_once_with(
            event_id=7,
            is_active=True,
            sale_start__lte=now,
            sale_end__gte=now,
        )

    def test_seat_suggestion_filters_are_normalized(self):
        self.assertEqual(
            parse_seat_suggestion_filters(
                {
                    "section_type": "vip",
                    "seat_type": "accessible",
                    "max_price": "100.00",
                    "accessible": "true",
                }
            ),
            {
                "section_type": "VIP",
                "seat_type": "ACCESSIBLE",
                "max_price": 100,
                "accessible": True,
            },
        )

    def test_invalid_seat_price_is_rejected(self):
        with self.assertRaises(ValidationError):
            parse_seat_suggestion_filters({"max_price": "-1"})


class AdminEventCategoryViewTests(SimpleTestCase):
    def test_category_management_is_admin_only(self):
        self.assertEqual(
            AdminEventCategoryListCreateView.permission_classes,
            [IsAdministrator],
        )

    @patch("apps.events.views.timezone.now")
    def test_category_creation_sets_created_at(self, now_mock):
        created_at = object()
        now_mock.return_value = created_at
        serializer = Mock()

        AdminEventCategoryListCreateView().perform_create(serializer)

        serializer.save.assert_called_once_with(created_at=created_at)

    def test_organisers_can_look_up_categories_for_event_creation(self):
        self.assertEqual(
            OrganiserEventCategoryListView.permission_classes,
            [IsOrganiser],
        )


class OrganiserLookupViewTests(SimpleTestCase):
    @patch("apps.events.views.get_event_seat_map")
    @patch("apps.events.views.get_owned_event")
    def test_event_seat_lookup_is_scoped_to_an_owned_event(
        self,
        get_owned_event_mock,
        get_event_seat_map_mock,
    ):
        user = SimpleNamespace(pk=12)
        event = SimpleNamespace(pk=34)
        seats = object()
        get_owned_event_mock.return_value = event
        get_event_seat_map_mock.return_value = seats
        view = OrganiserEventSeatListView()
        view.request = SimpleNamespace(user=user)
        view.kwargs = {"pk": event.pk}

        self.assertIs(view.get_queryset(), seats)
        get_owned_event_mock.assert_called_once_with(user=user, event_id=event.pk)
        get_event_seat_map_mock.assert_called_once_with(event.pk)

    @patch("apps.events.views.User.objects.filter")
    def test_staff_lookup_includes_only_active_booking_staff(self, filter_mock):
        queryset = filter_mock.return_value
        view = OrganiserStaffLookupView()

        view.get_queryset()

        filter_mock.assert_called_once_with(
            is_active=True,
            role__name__iexact="BOOKING_STAFF",
        )
        queryset.order_by.assert_called_once_with("first_name", "last_name", "id")


class IsOrganiserTests(SimpleTestCase):
    def test_only_organisers_are_allowed(self):
        permission = IsOrganiser()
        for role_name, expected in (
            ("ORGANISER", True),
            ("ADMIN", False),
            ("CUSTOMER", False),
        ):
            request = SimpleNamespace(
                user=SimpleNamespace(
                    is_authenticated=True,
                    role=SimpleNamespace(name=role_name),
                )
            )
            self.assertEqual(permission.has_permission(request, None), expected)
