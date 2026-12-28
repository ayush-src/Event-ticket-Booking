from django.urls import path

from apps.audit.views import (
    AdminAuditLogListView,
    AdminBookingListView,
    AdminEventListView,
    AdminPaymentListView,
    AdminRefundListView,
)

urlpatterns = [
    path("events/", AdminEventListView.as_view(), name="admin-events"),
    path("bookings/", AdminBookingListView.as_view(), name="admin-bookings"),
    path("payments/", AdminPaymentListView.as_view(), name="admin-payments"),
    path("refunds/", AdminRefundListView.as_view(), name="admin-refunds"),
    path("audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
]
