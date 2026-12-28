from django.db.models import Prefetch

from apps.events.models import EventSeat
from apps.reservations.models import Reservation, ReservationSeat


def reservation_queryset():
    seat_rows = ReservationSeat.objects.select_related(
        "event_seat__seat__section"
    ).order_by("event_seat__seat__section__name", "event_seat__seat__row_label")
    return Reservation.objects.prefetch_related(
        Prefetch("reservation_seats", queryset=seat_rows)
    )


def active_customer_reservations(customer_id, now):
    return reservation_queryset().filter(
        customer_id=customer_id,
        status="ACTIVE",
        expires_at__gt=now,
    ).order_by("-created_at", "-id")


def event_seats_for_update(event_seat_ids):
    return (
        EventSeat.objects.select_for_update()
        .select_related("event", "seat__section")
        .filter(pk__in=event_seat_ids)
        .order_by("pk")
    )
