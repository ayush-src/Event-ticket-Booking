from django.urls import path

from apps.bookings.views import (
    BookingDetailView,
    BookingListCreateView,
    BookingTicketsView,
)
from apps.cancellations.views import BookingCancellationPreviewView, BookingCancelView

urlpatterns = [
    path("", BookingListCreateView.as_view(), name="booking-list"),
    path(
        "<int:pk>/cancellation-preview/",
        BookingCancellationPreviewView.as_view(),
        name="booking-cancellation-preview",
    ),
    path(
        "<int:pk>/cancel/",
        BookingCancelView.as_view(),
        name="booking-cancel",
    ),
    path("<int:pk>/tickets/", BookingTicketsView.as_view(), name="booking-tickets"),
    path("<int:pk>/", BookingDetailView.as_view(), name="booking-detail"),
]
