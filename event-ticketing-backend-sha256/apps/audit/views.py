from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.permissions import IsAdministrator, IsOrganiserOrAdministrator
from apps.audit.serializers import (
    AdminEventSerializer,
    AuditLogSerializer,
)
from apps.audit.services import (
    audit_log_search,
    event_occupancy,
    event_revenue_by_category,
    parse_report_dates,
    report_average_booking_value,
    report_booking_trends,
    report_bookings,
    report_cancellations_and_refunds,
    report_payment_failures,
    report_sales,
)
from apps.bookings.models import Booking
from apps.bookings.serializers import BookingSerializer
from apps.cancellations.models import Refund
from apps.cancellations.serializers import RefundSerializer
from apps.events.models import Event
from apps.events.services import get_owned_event
from apps.payments.models import Payment
from apps.payments.serializers import PaymentSerializer


def _get_report_event(*, user, event_id):
    if user.role.name.upper() in {"ADMIN", "ADMINISTRATOR"}:
        return get_object_or_404(Event, pk=event_id)
    return get_owned_event(user=user, event_id=event_id)


class EventBookingsReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request, pk):
        event = _get_report_event(user=request.user, event_id=pk)
        dates = parse_report_dates(request.query_params)
        bookings = report_bookings(request.user, dates=dates).filter(
            event_id=event.pk
        ).select_related("event__venue").order_by("-created_at", "-id")
        return Response(BookingSerializer(bookings, many=True).data)


class EventOccupancyReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request, pk):
        event = _get_report_event(user=request.user, event_id=pk)
        return Response(event_occupancy(event_id=event.pk))


class EventRevenueReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request, pk):
        event = _get_report_event(user=request.user, event_id=pk)
        return Response(
            {
                "event_id": event.pk,
                "event_title": event.title,
                "categories": event_revenue_by_category(event_id=event.pk),
            }
        )


class SalesReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request):
        results = report_sales(
            request.user,
            dates=parse_report_dates(request.query_params),
        )
        return Response(list(results))


class CancellationsRefundsReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request):
        return Response(
            report_cancellations_and_refunds(
                request.user,
                dates=parse_report_dates(request.query_params),
            )
        )


class PaymentFailuresReportView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request):
        return Response(
            report_payment_failures(
                dates=parse_report_dates(request.query_params)
            )
        )


class BookingTrendsReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request):
        return Response(
            report_booking_trends(
                request.user,
                dates=parse_report_dates(request.query_params),
            )
        )


class AverageBookingValueReportView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request):
        return Response(
            report_average_booking_value(
                request.user,
                dates=parse_report_dates(request.query_params),
            )
        )


class AdminEventListView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request):
        events = Event.objects.all().order_by("-created_at", "-id")
        return Response(AdminEventSerializer(events, many=True).data)


class AdminBookingListView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request):
        bookings = Booking.objects.select_related("event__venue").order_by(
            "-created_at",
            "-id",
        )
        status_filter = request.query_params.get("status")
        if status_filter:
            allowed = {"PENDING", "CONFIRMED", "CANCELLED", "FAILED", "EXPIRED"}
            status_filter = status_filter.upper()
            if status_filter not in allowed:
                from rest_framework.exceptions import ValidationError

                raise ValidationError({"status": "Unsupported booking status."})
            bookings = bookings.filter(status=status_filter)
        return Response(BookingSerializer(bookings, many=True).data)


class AdminPaymentListView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request):
        payments = Payment.objects.all().order_by("-created_at", "-id")
        return Response(PaymentSerializer(payments, many=True).data)


class AdminRefundListView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request):
        refunds = Refund.objects.all().order_by("-created_at", "-id")
        return Response(RefundSerializer(refunds, many=True).data)


class AdminAuditLogListView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request):
        logs = audit_log_search(request.query_params)
        return Response(AuditLogSerializer(logs, many=True).data)
