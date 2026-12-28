from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_audit_log
from apps.bookings.models import Booking, BookingSeat, Ticket
from apps.cancellations.models import Cancellation, Refund
from apps.cancellations.selectors import customer_refunds
from apps.coupons.models import CouponRedemption
from apps.events.models import EventSeat
from apps.notifications.models import Notification
from apps.payments.models import Payment
from apps.reservations.models import Reservation
from apps.reservations.services import _release_reservations


CENT = Decimal("0.01")


def _cancellation_preview(*, booking, now):
    if booking.status not in {"PENDING", "CONFIRMED"}:
        raise ValidationError(
            {"status": "Only pending or confirmed bookings can be cancelled."}
        )
    if booking.event.start_datetime <= now:
        raise ValidationError(
            {"booking_id": "A booking cannot be cancelled after the event starts."}
        )

    paid_amount = Payment.objects.filter(
        booking_id=booking.pk,
        status="SUCCESS",
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    cutoff = booking.event.start_datetime - timedelta(
        days=settings.CANCELLATION_REFUND_CUTOFF_DAYS
    )
    eligible = now <= cutoff
    refund_percentage = (
        settings.CANCELLATION_REFUND_PERCENTAGE if eligible else 0
    )
    refund_amount = (paid_amount * Decimal(refund_percentage) / 100).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )
    return {
        "booking_id": booking.pk,
        "booking_reference": booking.booking_reference,
        "refund_percentage": refund_percentage,
        "refund_amount": min(refund_amount, paid_amount),
        "event_start": booking.event.start_datetime,
        "eligible": eligible,
    }


def preview_customer_cancellation(*, customer_id, booking_id, now=None):
    booking = get_object_or_404(
        Booking.objects.select_related("event"),
        pk=booking_id,
        customer_id=customer_id,
    )
    return _cancellation_preview(booking=booking, now=now or timezone.now())


def cancel_customer_booking(
    *,
    customer,
    booking_id,
    reason,
    request=None,
    now=None,
):
    now = now or timezone.now()
    booking_snapshot = get_object_or_404(
        Booking.objects.filter(customer_id=customer.pk),
        pk=booking_id,
    )
    try:
        with transaction.atomic():
            reservation = Reservation.objects.select_for_update().get(
                pk=booking_snapshot.reservation_id
            )
            booking = get_object_or_404(
                Booking.objects.select_for_update(),
                pk=booking_id,
                customer_id=customer.pk,
            )
            old_status = booking.status
            preview = _cancellation_preview(booking=booking, now=now)
            booking_seat_ids = list(
                BookingSeat.objects.filter(booking_id=booking.pk).values_list(
                    "id", flat=True
                )
            )
            tickets = list(
                Ticket.objects.select_for_update()
                .filter(booking_seat_id__in=booking_seat_ids)
                .order_by("id")
            )
            if any(ticket.status == "USED" for ticket in tickets):
                raise ValidationError(
                    {"status": "A checked-in booking cannot be cancelled."}
                )

            payments = list(
                Payment.objects.select_for_update().filter(
                    booking_id=booking.pk,
                    status="SUCCESS",
                ).order_by("id")
            )
            if len(payments) > 1:
                raise ValidationError(
                    {"payments": "The booking has multiple successful payments."}
                )
            payment = payments[0] if payments else None
            refund_amount = preview["refund_amount"] if payment else Decimal("0.00")
            cancellation = Cancellation.objects.create(
                booking_id=booking.pk,
                cancelled_by_id=customer.pk,
                reason=reason,
                cancellation_status=(
                    "APPROVED" if refund_amount > 0 else "COMPLETED"
                ),
                refund_amount=refund_amount,
                cancelled_at=now,
            )
            if payment and refund_amount > 0:
                Refund.objects.create(
                    cancellation_id=cancellation.pk,
                    payment_id=payment.pk,
                    refund_reference=f"RFD-{uuid4().hex.upper()}",
                    amount=refund_amount,
                    status="PENDING",
                    processed_at=None,
                    created_at=now,
                )

            if reservation.status == "ACTIVE":
                _release_reservations(
                    reservations=[reservation],
                    new_status="RELEASED",
                    now=now,
                )
            elif reservation.status == "CONFIRMED":
                event_seat_ids = BookingSeat.objects.filter(
                    booking_id=booking.pk
                ).values_list("event_seat_id", flat=True)
                EventSeat.objects.filter(
                    pk__in=event_seat_ids,
                    status="BOOKED",
                    seat__is_blocked=False,
                ).update(status="AVAILABLE", updated_at=now)
                EventSeat.objects.filter(
                    pk__in=event_seat_ids,
                    status="BOOKED",
                    seat__is_blocked=True,
                ).update(status="BLOCKED", updated_at=now)
                reservation.status = "RELEASED"
                reservation.updated_at = now
                reservation.save(update_fields=["status", "updated_at"])

            Ticket.objects.filter(
                booking_seat_id__in=booking_seat_ids,
                status="VALID",
            ).update(status="CANCELLED")
            booking.status = "CANCELLED"
            booking.save(update_fields=["status"])
            CouponRedemption.objects.filter(
                booking_id=booking.pk,
                status="PENDING",
            ).update(status="RELEASED", updated_at=now)
            Notification.objects.create(
                user_id=customer.pk,
                title="Booking cancelled",
                message=(
                    f"Booking {booking.booking_reference} was cancelled. "
                    f"Refund amount: {refund_amount}."
                ),
                notification_type="CANCELLATION_UPDATE",
                is_read=False,
                created_at=now,
            )
            record_audit_log(
                actor=customer,
                action="BOOKING_CANCELLED",
                entity_type="BOOKING",
                entity_id=booking.pk,
                request=request,
                old_values={"status": old_status},
                new_values={
                    "status": "CANCELLED",
                    "refund_amount": str(refund_amount),
                },
            )
            return cancellation
    except IntegrityError as exc:
        raise ValidationError(
            {"booking_id": "This booking has already been cancelled."}
        ) from exc


def get_customer_refund(*, customer_id, refund_id):
    return get_object_or_404(
        customer_refunds(customer_id),
        pk=refund_id,
    )
