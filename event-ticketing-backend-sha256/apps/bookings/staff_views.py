from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.permissions import IsBookingStaff
from apps.bookings.serializers import (
    BookingDetailSerializer,
    BookingReferenceLookupSerializer,
    CheckInSerializer,
    TicketSerializer,
    TicketVerificationSerializer,
)
from apps.bookings.models import BookingSeat, Ticket
from apps.bookings.staff_services import (
    check_in_ticket,
    lookup_staff_booking,
    staff_check_ins,
    staff_events,
    verify_ticket,
)
from apps.events.models import EventStaff


class StaffEventListView(APIView):
    permission_classes = [IsBookingStaff]

    def get(self, request):
        events = staff_events(request.user.pk)
        return Response(
            [
                {
                    "id": event.pk,
                    "title": event.title,
                    "start_datetime": event.start_datetime,
                    "end_datetime": event.end_datetime,
                    "status": event.status,
                    "venue": event.venue.name,
                }
                for event in events
            ]
        )


class StaffBookingLookupView(APIView):
    permission_classes = [IsBookingStaff]

    def get(self, request):
        serializer = BookingReferenceLookupSerializer(
            data={"booking_reference": request.query_params.get("booking_reference")}
        )
        serializer.is_valid(raise_exception=True)
        booking = lookup_staff_booking(
            staff_id=request.user.pk,
            booking_reference=serializer.validated_data["booking_reference"],
        )
        tickets = TicketSerializer(
            booking_tickets(booking.pk),
            many=True,
        ).data
        return Response(
            {
                "booking": BookingDetailSerializer(booking).data,
                "tickets": tickets,
            }
        )


class StaffTicketVerifyView(APIView):
    permission_classes = [IsBookingStaff]

    def post(self, request):
        serializer = TicketVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            verify_ticket(
                staff_id=request.user.pk,
                ticket_code=serializer.validated_data["ticket_code"],
            )
        )


class StaffTicketCheckInView(APIView):
    permission_classes = [IsBookingStaff]

    def post(self, request):
        serializer = TicketVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        check_in, result = check_in_ticket(
            staff=request.user,
            ticket_code=serializer.validated_data["ticket_code"],
            request=request,
        )
        return Response(
            {"check_in": CheckInSerializer(check_in).data, **result},
            status=(
                status.HTTP_201_CREATED
                if result["valid"]
                else status.HTTP_409_CONFLICT
            ),
        )


class StaffEventCheckInListView(APIView):
    permission_classes = [IsBookingStaff]

    def get(self, request, pk):
        check_ins = staff_check_ins(
            staff_id=request.user.pk,
            event_id=pk,
        )
        return Response(CheckInSerializer(check_ins, many=True).data)


def booking_tickets(booking_id):
    seat_ids = BookingSeat.objects.filter(
        booking_id=booking_id
    ).values_list("id", flat=True)
    return Ticket.objects.filter(booking_seat_id__in=seat_ids).order_by("id")


