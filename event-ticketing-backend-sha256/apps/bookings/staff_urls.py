from django.urls import path

from apps.bookings.staff_views import (
    StaffBookingLookupView,
    StaffEventCheckInListView,
    StaffEventListView,
    StaffTicketCheckInView,
    StaffTicketVerifyView,
)

urlpatterns = [
    path("staff/events/", StaffEventListView.as_view(), name="staff-events"),
    path(
        "staff/bookings/lookup/",
        StaffBookingLookupView.as_view(),
        name="staff-booking-lookup",
    ),
    path(
        "staff/tickets/verify/",
        StaffTicketVerifyView.as_view(),
        name="staff-ticket-verify",
    ),
    path(
        "staff/tickets/check-in/",
        StaffTicketCheckInView.as_view(),
        name="staff-ticket-check-in",
    ),
    path(
        "staff/events/<int:pk>/check-ins/",
        StaffEventCheckInListView.as_view(),
        name="staff-event-check-ins",
    ),
]
