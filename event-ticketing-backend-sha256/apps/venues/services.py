from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.events.models import EventSeat
from apps.venues.models import Section, Seat, Venue


def create_section(*, venue_id, validated_data):
    with transaction.atomic():
        venue = get_object_or_404(Venue.objects.select_for_update(), pk=venue_id)
        used_capacity = (
            Section.objects.filter(venue=venue).aggregate(total=Sum("capacity"))[
                "total"
            ]
            or 0
        )
        if used_capacity + validated_data["capacity"] > venue.total_capacity:
            raise ValidationError(
                {"capacity": "Combined section capacity exceeds the venue capacity."}
            )
        try:
            return Section.objects.create(
                venue=venue,
                created_at=timezone.now(),
                **validated_data,
            )
        except IntegrityError as exc:
            raise ValidationError(
                {"name": "A section with this name already exists at the venue."}
            ) from exc


def create_seats_in_bulk(*, section_id, rows):
    with transaction.atomic():
        section = get_object_or_404(
            Section.objects.select_for_update().select_related("venue"),
            pk=section_id,
        )
        existing_count = Seat.objects.filter(section=section).count()
        planned = [
            (row["row_label"], seat_number)
            for row in rows
            for seat_number in row["seat_numbers"]
        ]
        if existing_count + len(planned) > section.capacity:
            raise ValidationError(
                {"rows": "The requested seats exceed the section capacity."}
            )

        existing_positions = set(
            Seat.objects.filter(section=section).values_list(
                "row_label", "seat_number"
            )
        )
        if any(position in existing_positions for position in planned):
            raise ValidationError(
                {"rows": "One or more seats already exist in this section."}
            )

        now = timezone.now()
        seats = [
            Seat(
                section=section,
                row_label=row["row_label"],
                seat_number=seat_number,
                seat_type=row["seat_type"],
                is_accessible=row["is_accessible"],
                created_at=now,
            )
            for row in rows
            for seat_number in row["seat_numbers"]
        ]
        try:
            Seat.objects.bulk_create(seats)
        except IntegrityError as exc:
            raise ValidationError(
                {"rows": "The requested seat positions conflict with existing seats."}
            ) from exc
        return Seat.objects.filter(section=section).order_by(
            "row_label", "seat_number", "id"
        )


def update_venue_seat(serializer):
    with transaction.atomic():
        seat = get_object_or_404(
            Seat.objects.select_for_update(),
            pk=serializer.instance.pk,
        )
        if (
            serializer.validated_data.get("is_blocked") is True
            and EventSeat.objects.select_for_update().filter(
                seat=seat,
                status__in=["HELD", "BOOKED"],
            ).exists()
        ):
            raise ValidationError(
                {
                    "is_blocked": (
                        "A seat with an active hold or booking cannot be blocked."
                    )
                }
            )
        serializer.instance = seat
        serializer.save()
