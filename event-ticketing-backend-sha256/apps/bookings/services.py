import secrets
from uuid import uuid4

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_audit_log
from apps.bookings.models import Booking, BookingSeat, Ticket
from apps.bookings.pricing import build_price_quote
from apps.coupons.models import CouponRedemption
from apps.events.models import Event, EventSeat
from apps.events.selectors import get_saleable_ticket_category_names
from apps.notifications.models import Notification
from apps.reservations.models import Reservation, ReservationSeat


def create_booking(*, customer, reservation_id, coupon_code=None, request=None):
    try:
        with transaction.atomic():
            get_object_or_404(
                Reservation.objects.select_for_update(),
                pk=reservation_id,
                customer_id=customer.pk,
            )
            existing = Booking.objects.select_for_update().filter(
                reservation_id=reservation_id
            ).first()
            if existing:
                if existing.status in {"PENDING", "CONFIRMED"}:
                    return existing, False
                raise ValidationError(
                    {"reservation_id": "This reservation already has a closed booking."}
                )

            quote = build_price_quote(
                customer_id=customer.pk,
                reservation_id=reservation_id,
                coupon_code=coupon_code,
                lock=True,
            )
            now = timezone.now()
            booking = Booking.objects.create(
                customer_id=customer.pk,
                event_id=quote["event"].pk,
                reservation_id=reservation_id,
                booking_reference=f"BKG-{uuid4().hex.upper()}",
                total_ticket_amount=quote["subtotal"],
                discount_amount=quote["discount_amount"],
                tax_amount=quote["tax_amount"],
                service_fee=quote["service_fee"],
                final_amount=quote["final_amount"],
                status="PENDING",
                booked_at=None,
                created_at=now,
            )
            BookingSeat.objects.bulk_create(
                [
                    BookingSeat(
                        booking_id=booking.pk,
                        event_seat_id=item["event_seat_id"],
                        ticket_category_id=item["ticket_category_id"],
                        unit_price=item["unit_price"],
                        tax_amount=item["tax_amount"],
                        created_at=now,
                    )
                    for item in quote["items"]
                ]
            )
            if quote["coupon"]:
                CouponRedemption.objects.create(
                    coupon_id=quote["coupon"].pk,
                    booking_id=booking.pk,
                    discount_amount=quote["discount_amount"],
                    status="PENDING",
                    created_at=now,
                    updated_at=now,
                )
            record_audit_log(
                actor=customer,
                action="BOOKING_CREATED",
                entity_type="BOOKING",
                entity_id=booking.pk,
                request=request,
                new_values={
                    "status": booking.status,
                    "reservation_id": reservation_id,
                    "final_amount": str(booking.final_amount),
                },
            )
            if booking.final_amount == 0:
                confirm_paid_booking(booking=booking, now=now, request=request)
            return booking, True
    except IntegrityError as exc:
        raise ValidationError(
            {"reservation_id": "This reservation already has a booking."}
        ) from exc


def get_customer_booking(*, customer_id, booking_id):
    return get_object_or_404(
        Booking.objects.select_related("event__venue"),
        pk=booking_id,
        customer_id=customer_id,
    )


def get_customer_booking_tickets(*, customer_id, booking_id):
    booking = get_customer_booking(customer_id=customer_id, booking_id=booking_id)
    if booking.status != "CONFIRMED":
        raise ValidationError(
            {"status": "Tickets are available after payment confirms the booking."}
        )
    booking_seat_ids = BookingSeat.objects.filter(
        booking_id=booking.pk
    ).values_list("id", flat=True)
    return Ticket.objects.filter(
        booking_seat_id__in=booking_seat_ids
    ).order_by("id")


def confirm_paid_booking(*, booking, now, request=None):
    reservation = Reservation.objects.select_for_update().get(
        pk=booking.reservation_id
    )
    if reservation.status != "ACTIVE" or reservation.expires_at <= now:
        raise ValidationError(
            {"booking_id": "The seat reservation has expired; payment cannot be accepted."}
        )

    event = Event.objects.get(pk=booking.event_id)
    if (
        event.status != "PUBLISHED"
        or event.start_datetime <= now
        or not event.booking_start <= now <= event.booking_end
    ):
        raise ValidationError(
            {"booking_id": "The event is no longer accepting payment."}
        )
    reservation_seats = list(
        ReservationSeat.objects.select_for_update()
        .select_related("event_seat__seat__section")
        .filter(reservation_id=reservation.pk)
        .order_by("event_seat_id")
    )
    if not reservation_seats or any(
        row.active_event_seat_id != row.event_seat_id
        or row.event_seat.status != "HELD"
        for row in reservation_seats
    ):
        raise ValidationError(
            {"booking_id": "The reserved seats are no longer held."}
        )
    saleable_categories = get_saleable_ticket_category_names(event.pk, now)
    if any(
        row.event_seat.seat.section.section_type.upper() not in saleable_categories
        for row in reservation_seats
    ):
        raise ValidationError(
            {"booking_id": "One or more tickets are outside their sale window."}
        )

    event_seat_ids = [row.event_seat_id for row in reservation_seats]
    EventSeat.objects.filter(pk__in=event_seat_ids, status="HELD").update(
        status="BOOKED",
        updated_at=now,
    )
    ReservationSeat.objects.filter(
        reservation_id=reservation.pk,
        active_event_seat_id__isnull=False,
    ).update(active_event_seat_id=None)
    reservation.status = "CONFIRMED"
    reservation.updated_at = now
    reservation.save(update_fields=["status", "updated_at"])

    booking.status = "CONFIRMED"
    booking.booked_at = now
    booking.save(update_fields=["status", "booked_at"])
    booking_seats = list(
        BookingSeat.objects.filter(booking_id=booking.pk).order_by("id")
    )
    Ticket.objects.bulk_create(
        [
            Ticket(
                booking_seat_id=booking_seat.pk,
                ticket_code=secrets.token_urlsafe(32),
                status="VALID",
                issued_at=now,
            )
            for booking_seat in booking_seats
        ]
    )

    redemption = CouponRedemption.objects.select_for_update().filter(
        booking_id=booking.pk,
        status="PENDING",
    ).first()
    if redemption:
        from django.db.models import F

        from apps.coupons.models import Coupon

        Coupon.objects.select_for_update().get(pk=redemption.coupon_id)
        Coupon.objects.filter(pk=redemption.coupon_id).update(
            used_count=F("used_count") + 1
        )
        redemption.status = "REDEEMED"
        redemption.updated_at = now
        redemption.save(update_fields=["status", "updated_at"])

    Notification.objects.create(
        user_id=booking.customer_id,
        title="Booking confirmed",
        message=f"Your booking {booking.booking_reference} is confirmed.",
        notification_type="BOOKING_CONFIRMATION",
        is_read=False,
        created_at=now,
    )
    record_audit_log(
        actor=None,
        action="BOOKING_CONFIRMED",
        entity_type="BOOKING",
        entity_id=booking.pk,
        request=request,
        old_values={"status": "PENDING"},
        new_values={"status": "CONFIRMED"},
    )
