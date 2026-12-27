from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from django.urls import resolve, reverse
from django.utils import timezone
from rest_framework.test import APIRequestFactory
from rest_framework.exceptions import ValidationError

from apps.audit import views as audit_views
from apps.bookings import pricing
from apps.bookings import staff_views
from apps.bookings.permissions import IsBookingStaff
from apps.bookings.views import (
    BookingDetailView,
    BookingListCreateView,
    BookingTicketsView,
    ReservationPriceQuoteView,
)
from apps.cancellations import views as cancellation_views
from apps.cancellations.services import _cancellation_preview
from apps.coupons import views as coupon_views
from apps.coupons.serializers import CouponSerializer
from apps.notifications import views as notification_views
from apps.payments import views as payment_views


class RemainingApiRouteTests(SimpleTestCase):
    def test_remaining_routes_resolve(self):
        cases = [
            ("reservation-price-quote", "/api/v1/reservations/3/price-quote/", {"reservation_id": 3}, ReservationPriceQuoteView),
            ("booking-list", "/api/v1/bookings/", None, BookingListCreateView),
            ("booking-detail", "/api/v1/bookings/3/", {"pk": 3}, BookingDetailView),
            ("booking-tickets", "/api/v1/bookings/3/tickets/", {"pk": 3}, BookingTicketsView),
            ("booking-cancellation-preview", "/api/v1/bookings/3/cancellation-preview/", {"pk": 3}, cancellation_views.BookingCancellationPreviewView),
            ("booking-cancel", "/api/v1/bookings/3/cancel/", {"pk": 3}, cancellation_views.BookingCancelView),
            ("payment-list", "/api/v1/payments/", None, payment_views.PaymentListCreateView),
            ("payment-detail", "/api/v1/payments/3/", {"pk": 3}, payment_views.PaymentDetailView),
            ("refund-list", "/api/v1/refunds/", None, cancellation_views.RefundListView),
            ("refund-detail", "/api/v1/refunds/3/", {"pk": 3}, cancellation_views.RefundDetailView),
            ("coupon-validate", "/api/v1/coupons/validate/", None, coupon_views.CouponValidateView),
            ("organiser-coupon-list", "/api/v1/organiser/coupons/", None, coupon_views.OrganiserCouponListCreateView),
            ("organiser-coupon-detail", "/api/v1/organiser/coupons/3/", {"pk": 3}, coupon_views.OrganiserCouponDetailView),
            ("notification-list", "/api/v1/notifications/", None, notification_views.NotificationListView),
            ("notification-unread-count", "/api/v1/notifications/unread-count/", None, notification_views.NotificationUnreadCountView),
            ("notification-read-all", "/api/v1/notifications/read-all/", None, notification_views.NotificationReadAllView),
            ("notification-read", "/api/v1/notifications/3/read/", {"pk": 3}, notification_views.NotificationReadView),
            ("staff-events", "/api/v1/staff/events/", None, staff_views.StaffEventListView),
            ("staff-booking-lookup", "/api/v1/staff/bookings/lookup/", None, staff_views.StaffBookingLookupView),
            ("staff-ticket-verify", "/api/v1/staff/tickets/verify/", None, staff_views.StaffTicketVerifyView),
            ("staff-ticket-check-in", "/api/v1/staff/tickets/check-in/", None, staff_views.StaffTicketCheckInView),
            ("staff-event-check-ins", "/api/v1/staff/events/3/check-ins/", {"pk": 3}, staff_views.StaffEventCheckInListView),
            ("report-sales", "/api/v1/reports/sales/", None, audit_views.SalesReportView),
            ("report-cancellations-refunds", "/api/v1/reports/cancellations-refunds/", None, audit_views.CancellationsRefundsReportView),
            ("report-payment-failures", "/api/v1/reports/payment-failures/", None, audit_views.PaymentFailuresReportView),
            ("report-booking-trends", "/api/v1/reports/booking-trends/", None, audit_views.BookingTrendsReportView),
            ("report-average-booking-value", "/api/v1/reports/average-booking-value/", None, audit_views.AverageBookingValueReportView),
            ("organiser-event-bookings-report", "/api/v1/organiser/events/3/bookings/", {"pk": 3}, audit_views.EventBookingsReportView),
            ("organiser-event-occupancy-report", "/api/v1/organiser/events/3/occupancy/", {"pk": 3}, audit_views.EventOccupancyReportView),
            ("organiser-event-revenue-report", "/api/v1/organiser/events/3/revenue/", {"pk": 3}, audit_views.EventRevenueReportView),
            ("admin-events", "/api/v1/admin/events/", None, audit_views.AdminEventListView),
            ("admin-bookings", "/api/v1/admin/bookings/", None, audit_views.AdminBookingListView),
            ("admin-payments", "/api/v1/admin/payments/", None, audit_views.AdminPaymentListView),
            ("admin-refunds", "/api/v1/admin/refunds/", None, audit_views.AdminRefundListView),
            ("admin-audit-logs", "/api/v1/admin/audit-logs/", None, audit_views.AdminAuditLogListView),
        ]
        for name, expected_path, kwargs, expected_view in cases:
            path = reverse(name, kwargs=kwargs)
            self.assertEqual(path, expected_path)
            self.assertIs(resolve(path).func.view_class, expected_view)


class BookingTotalsTests(SimpleTestCase):
    def test_discount_tax_and_fee_are_consistent_across_seats(self):
        line_items = [
            {"unit_price": Decimal("10.00")},
            {"unit_price": Decimal("20.00")},
        ]

        totals = pricing.calculate_booking_totals(
            line_items=line_items,
            discount=Decimal("5.00"),
            tax_rate=Decimal("0.10"),
            service_fee_rate=Decimal("0.05"),
        )

        self.assertEqual(totals["subtotal"], Decimal("30.00"))
        self.assertEqual(totals["discount_amount"], Decimal("5.00"))
        self.assertEqual(totals["tax_amount"], Decimal("2.50"))
        self.assertEqual(totals["service_fee"], Decimal("1.25"))
        self.assertEqual(totals["final_amount"], Decimal("28.75"))
        self.assertEqual(
            sum(item["tax_amount"] for item in line_items),
            totals["tax_amount"],
        )

    def test_discount_cannot_exceed_ticket_subtotal(self):
        with self.assertRaises(ValidationError):
            pricing.calculate_booking_totals(
                line_items=[{"unit_price": Decimal("5.00")}],
                discount=Decimal("6.00"),
                tax_rate=Decimal("0"),
                service_fee_rate=Decimal("0"),
            )

    def test_small_discount_and_tax_are_allocated_without_negative_seat_tax(self):
        line_items = [
            {"unit_price": Decimal("1.00")}
            for _ in range(6)
        ]

        totals = pricing.calculate_booking_totals(
            line_items=line_items,
            discount=Decimal("0.04"),
            tax_rate=Decimal("0.50"),
            service_fee_rate=Decimal("0"),
        )

        self.assertEqual(totals["tax_amount"], Decimal("2.98"))
        self.assertEqual(
            sum(item["tax_amount"] for item in line_items),
            totals["tax_amount"],
        )
        self.assertTrue(all(item["tax_amount"] >= 0 for item in line_items))


class CancellationPolicyTests(SimpleTestCase):
    @override_settings(
        CANCELLATION_REFUND_CUTOFF_DAYS=7,
        CANCELLATION_REFUND_PERCENTAGE=100,
    )
    @patch("apps.cancellations.services.Payment.objects.filter")
    def test_refund_is_full_at_seven_day_cutoff_and_zero_inside_it(self, filter_mock):
        filter_mock.return_value.aggregate.return_value = {
            "total": Decimal("125.50")
        }
        event_start = timezone.now() + timedelta(days=10)
        booking = SimpleNamespace(
            pk=7,
            status="CONFIRMED",
            booking_reference="BKG-TEST",
            event=SimpleNamespace(start_datetime=event_start),
        )

        full_refund = _cancellation_preview(
            booking=booking,
            now=event_start - timedelta(days=7),
        )
        no_refund = _cancellation_preview(
            booking=booking,
            now=event_start - timedelta(days=6),
        )

        self.assertEqual(full_refund["refund_amount"], Decimal("125.50"))
        self.assertEqual(full_refund["refund_percentage"], 100)
        self.assertEqual(no_refund["refund_amount"], Decimal("0.00"))
        self.assertEqual(no_refund["refund_percentage"], 0)


class CouponValidationTests(SimpleTestCase):
    @patch("apps.coupons.serializers.Coupon.objects.filter")
    def test_percentage_discount_cannot_exceed_one_hundred(self, filter_mock):
        filter_mock.return_value.exists.return_value = False
        now = timezone.now()
        serializer = CouponSerializer(
            data={
                "code": "OVERLIMIT",
                "discount_type": "PERCENTAGE",
                "discount_value": "100.01",
                "valid_from": now.isoformat(),
                "valid_until": (now + timedelta(days=1)).isoformat(),
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("discount_value", serializer.errors)


class StaffPermissionTests(SimpleTestCase):
    def test_only_booking_staff_role_is_allowed(self):
        factory = APIRequestFactory()
        request = factory.get("/")
        request.user = SimpleNamespace(
            is_authenticated=True,
            role=SimpleNamespace(name="BOOKING_STAFF"),
        )

        self.assertTrue(IsBookingStaff().has_permission(request, None))
        request.user.role.name = "CUSTOMER"
        self.assertFalse(IsBookingStaff().has_permission(request, None))
