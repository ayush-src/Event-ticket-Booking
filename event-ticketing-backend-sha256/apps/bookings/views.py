from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.permissions import IsCustomer
from apps.bookings.pricing import build_price_quote
from apps.bookings.selectors import customer_bookings
from apps.bookings.serializers import (
    BookingCreateSerializer,
    BookingDetailSerializer,
    BookingSerializer,
    PriceQuoteInputSerializer,
    TicketSerializer,
)
from apps.bookings.services import (
    create_booking,
    get_customer_booking,
    get_customer_booking_tickets,
)


class BookingListCreateView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        bookings = customer_bookings(request.user.pk)
        return Response(BookingSerializer(bookings, many=True).data)

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking, created = create_booking(
            customer=request.user,
            reservation_id=serializer.validated_data["reservation_id"],
            coupon_code=serializer.validated_data.get("coupon_code"),
            request=request,
        )
        return Response(
            BookingDetailSerializer(booking).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class BookingDetailView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        booking = get_customer_booking(
            customer_id=request.user.pk,
            booking_id=pk,
        )
        return Response(BookingDetailSerializer(booking).data)


class BookingTicketsView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        tickets = get_customer_booking_tickets(
            customer_id=request.user.pk,
            booking_id=pk,
        )
        return Response(TicketSerializer(tickets, many=True).data)


class ReservationPriceQuoteView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, reservation_id):
        serializer = PriceQuoteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quote = build_price_quote(
            customer_id=request.user.pk,
            reservation_id=reservation_id,
            coupon_code=serializer.validated_data.get("coupon_code"),
        )
        return Response(
            {
                "reservation_id": reservation_id,
                "event_id": quote["event"].pk,
                "subtotal": quote["subtotal"],
                "discount_amount": quote["discount_amount"],
                "tax_amount": quote["tax_amount"],
                "service_fee": quote["service_fee"],
                "final_amount": quote["final_amount"],
                "currency": settings.TICKET_CURRENCY,
                "expires_at": quote["expires_at"],
            }
        )
