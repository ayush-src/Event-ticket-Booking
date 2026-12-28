from django.urls import path

from apps.audit.views import (
    AverageBookingValueReportView,
    BookingTrendsReportView,
    CancellationsRefundsReportView,
    EventBookingsReportView,
    EventOccupancyReportView,
    EventRevenueReportView,
    PaymentFailuresReportView,
    SalesReportView,
)

urlpatterns = [
    path(
        "organiser/events/<int:pk>/bookings/",
        EventBookingsReportView.as_view(),
        name="organiser-event-bookings-report",
    ),
    path(
        "organiser/events/<int:pk>/occupancy/",
        EventOccupancyReportView.as_view(),
        name="organiser-event-occupancy-report",
    ),
    path(
        "organiser/events/<int:pk>/revenue/",
        EventRevenueReportView.as_view(),
        name="organiser-event-revenue-report",
    ),
    path("reports/sales/", SalesReportView.as_view(), name="report-sales"),
    path(
        "reports/cancellations-refunds/",
        CancellationsRefundsReportView.as_view(),
        name="report-cancellations-refunds",
    ),
    path(
        "reports/payment-failures/",
        PaymentFailuresReportView.as_view(),
        name="report-payment-failures",
    ),
    path(
        "reports/booking-trends/",
        BookingTrendsReportView.as_view(),
        name="report-booking-trends",
    ),
    path(
        "reports/average-booking-value/",
        AverageBookingValueReportView.as_view(),
        name="report-average-booking-value",
    ),
]
