from django.urls import path

from apps.bookings.views import ReservationPriceQuoteView
from apps.reservations.views import ReservationDetailView, ReservationListCreateView

urlpatterns = [
    path("", ReservationListCreateView.as_view(), name="reservation-list"),
    path(
        "<int:reservation_id>/price-quote/",
        ReservationPriceQuoteView.as_view(),
        name="reservation-price-quote",
    ),
    path("<int:pk>/", ReservationDetailView.as_view(), name="reservation-detail"),
]
