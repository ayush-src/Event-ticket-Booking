from datetime import timedelta
from uuid import uuid4

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.bookings.models import Booking
from apps.coupons.models import CouponRedemption
from apps.events.models import Event, EventSeat
from apps.events.selectors import get_saleable_ticket_category_names
from apps.reservations.models import Reservation, ReservationSeat
from apps.reservations.selectors import (
    active_customer_reservations,
    event_seats_for_update,
    reservation_queryset,
)

HOLD_DURATION = timedelta(minutes=10)
MAX_SEATS_PER_RESERVATION = 8


def _release_reservations(*, reservations, new_status, now):
    reservation_ids = [reservation.pk for reservation in reservations]
    if not reservation_ids:
        return 0

    event_seat_ids = list(
        ReservationSeat.objects.filter(
            reservation_id__in=reservation_ids,
            active_event_seat_id__isnull=False,
        ).values_list("active_event_seat_id", flat=True)
    )
    if event_seat_ids:
        EventSeat.objects.filter(
            pk__in=event_seat_ids,
            status="HELD",
            seat__is_blocked=False,
        ).update(status="AVAILABLE", updated_at=now)
        EventSeat.objects.filter(
            pk__in=event_seat_ids,
            status="HELD",
            seat__is_blocked=True,
        ).update(status="BLOCKED", updated_at=now)
        ReservationSeat.objects.filter(
            reservation_id__in=reservation_ids,
            active_event_seat_id__isnull=False,
        ).update(active_event_seat_id=None)

    Reservation.objects.filter(pk__in=reservation_ids).update(
        status=new_status,
        updated_at=now,
    )
    pending_booking_ids = list(
        Booking.objects.filter(
            reservation_id__in=reservation_ids,
            status="PENDING",
        ).values_list("id", flat=True)
    )
    Booking.objects.filter(pk__in=pending_booking_ids).update(status="EXPIRED")
    CouponRedemption.objects.filter(
        booking_id__in=pending_booking_ids,
        status="PENDING",
    ).update(status="RELEASED", updated_at=now)
    return len(reservation_ids)


def expire_due_reservations(*, now=None, batch_size=500):
    now = now or timezone.now()
    expired_count = 0
    while True:
        with transaction.atomic():
            reservations = list(
                Reservation.objects.select_for_update()
                .filter(status="ACTIVE", expires_at__lte=now)
                .order_by("id")[:batch_size]
            )
            if not reservations:
                return expired_count
            expired_count += _release_reservations(
                reservations=reservations,
                new_status="EXPIRED",
                now=now,
            )


def create_reservation(*, customer, event_seat_ids):
    if len(event_seat_ids) > MAX_SEATS_PER_RESERVATION:
        raise ValidationError(
            {"event_seat_ids": "A reservation can hold at most 8 seats."}
        )

    now = timezone.now()
    expire_due_reservations(now=now)
    try:
        with transaction.atomic():
            event_ids = set(
                EventSeat.objects.filter(pk__in=event_seat_ids).values_list(
                    "event_id", flat=True
                )
            )
            if len(event_ids) != 1:
                raise ValidationError(
                    {
                        "event_seat_ids": (
                            "All requested seats must exist and belong to one event."
                        )
                    }
                )

            event = Event.objects.select_for_update().get(pk=event_ids.pop())
            seats = list(event_seats_for_update(event_seat_ids))
            if len(seats) != len(event_seat_ids):
                raise ValidationError(
                    {"event_seat_ids": "One or more event seats do not exist."}
                )
            if any(seat.event_id != event.pk for seat in seats):
                raise ValidationError(
                    {"event_seat_ids": "All seats must belong to the same event."}
                )
            if event.status != "PUBLISHED":
                raise ValidationError(
                    {"event_id": "Seats can only be held for a published event."}
                )
            if event.start_datetime <= now:
                raise ValidationError({"event_id": "The event has already started."})
            if not event.booking_start <= now <= event.booking_end:
                raise ValidationError(
                    {"event_id": "The event is outside its booking window."}
                )
            saleable_categories = get_saleable_ticket_category_names(event.pk, now)
            if any(
                seat.seat.section.section_type.upper() not in saleable_categories
                for seat in seats
            ):
                raise ValidationError(
                    {
                        "event_seat_ids": (
                            "One or more seats are outside their ticket sale window."
                        )
                    }
                )
            unavailable = [
                seat.pk
                for seat in seats
                if seat.status != "AVAILABLE" or seat.seat.is_blocked
            ]
            if unavailable:
                raise ValidationError(
                    {
                        "event_seat_ids": (
                            "One or more requested seats are no longer available."
                        )
                    }
                )

            reservation = Reservation.objects.create(
                customer_id=customer.pk,
                event_id=event.pk,
                reservation_reference=f"RSV-{uuid4().hex.upper()}",
                status="ACTIVE",
                expires_at=now + HOLD_DURATION,
                created_at=now,
                updated_at=now,
            )
            ReservationSeat.objects.bulk_create(
                [
                    ReservationSeat(
                        reservation=reservation,
                        event_seat=seat,
                        active_event_seat_id=seat.pk,
                        created_at=now,
                    )
                    for seat in seats
                ]
            )
            EventSeat.objects.filter(pk__in=event_seat_ids).update(
                status="HELD",
                updated_at=now,
            )
            return reservation_queryset().get(pk=reservation.pk)
    except IntegrityError as exc:
        raise ValidationError(
            {"event_seat_ids": "One or more requested seats were just held by another customer."}
        ) from exc


def get_customer_reservation(*, customer_id, reservation_id):
    return get_object_or_404(
        reservation_queryset(),
        pk=reservation_id,
        customer_id=customer_id,
    )


def release_customer_reservation(*, customer_id, reservation_id):
    with transaction.atomic():
        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            pk=reservation_id,
            customer_id=customer_id,
        )
        if reservation.status != "ACTIVE":
            raise ValidationError(
                {"status": "Only an active reservation can be released."}
            )
        now = timezone.now()
        _release_reservations(
            reservations=[reservation],
            new_status="RELEASED",
            now=now,
        )
    return get_customer_reservation(
        customer_id=customer_id,
        reservation_id=reservation_id,
    )
