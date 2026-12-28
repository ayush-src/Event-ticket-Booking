from rest_framework import serializers

from apps.events.models import EventSeat
from apps.reservations.models import Reservation, ReservationSeat


class ReservationCreateSerializer(serializers.Serializer):
    event_seat_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1,
        max_length=8,
    )

    def validate_event_seat_ids(self, values):
        if len(values) != len(set(values)):
            raise serializers.ValidationError(
                "A seat can only be included once in a reservation."
            )
        return values


class ReservationSeatSerializer(serializers.ModelSerializer):
    event_seat_id = serializers.IntegerField(source="event_seat.id", read_only=True)
    section = serializers.CharField(source="event_seat.seat.section.name", read_only=True)
    row_label = serializers.CharField(source="event_seat.seat.row_label", read_only=True)
    seat_number = serializers.CharField(
        source="event_seat.seat.seat_number",
        read_only=True,
    )
    price = serializers.DecimalField(
        source="event_seat.current_price",
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = ReservationSeat
        fields = [
            "event_seat_id",
            "section",
            "row_label",
            "seat_number",
            "price",
        ]


class ReservationSerializer(serializers.ModelSerializer):
    seats = ReservationSeatSerializer(
        source="reservation_seats",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Reservation
        fields = [
            "id",
            "reservation_reference",
            "event_id",
            "status",
            "expires_at",
            "created_at",
            "seats",
        ]
        read_only_fields = fields
