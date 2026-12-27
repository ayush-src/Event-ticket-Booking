from rest_framework import serializers

from apps.bookings.models import Booking, BookingSeat, CheckIn, Ticket


class BookingCreateSerializer(serializers.Serializer):
    reservation_id = serializers.IntegerField(min_value=1)
    coupon_code = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        trim_whitespace=True,
    )


class PriceQuoteInputSerializer(serializers.Serializer):
    coupon_code = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        trim_whitespace=True,
    )


class BookingSeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingSeat
        fields = [
            "event_seat_id",
            "ticket_category_id",
            "unit_price",
            "tax_amount",
        ]


class BookingSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_reference",
            "event_id",
            "event_title",
            "total_ticket_amount",
            "discount_amount",
            "tax_amount",
            "service_fee",
            "final_amount",
            "status",
            "booked_at",
            "created_at",
        ]
        read_only_fields = fields


class BookingDetailSerializer(BookingSerializer):
    seats = serializers.SerializerMethodField()

    class Meta(BookingSerializer.Meta):
        fields = [*BookingSerializer.Meta.fields, "seats"]

    def get_seats(self, booking):
        return BookingSeatSerializer(
            BookingSeat.objects.filter(booking_id=booking.pk).order_by("id"),
            many=True,
        ).data


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ["id", "booking_seat_id", "ticket_code", "status", "issued_at"]
        read_only_fields = fields


class CheckInSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckIn
        fields = ["id", "ticket_id", "staff_id", "checked_in_at", "status"]
        read_only_fields = fields


class TicketVerificationSerializer(serializers.Serializer):
    ticket_code = serializers.CharField(max_length=100, trim_whitespace=True)


class BookingReferenceLookupSerializer(serializers.Serializer):
    booking_reference = serializers.CharField(max_length=50, trim_whitespace=True)


