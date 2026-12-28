from uuid import uuid4

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from apps.audit.services import record_audit_log
from apps.bookings.models import Booking
from apps.bookings.services import confirm_paid_booking
from apps.payments.models import Payment
from apps.reservations.models import Reservation


class PaymentConflict(APIException):
    status_code = 409
    default_detail = "The booking has already been paid or the key was reused."
    default_code = "payment_conflict"


def _get_idempotent_payment(*, key, booking_id, customer_id, payment_method):
    payment = Payment.objects.filter(idempotency_key=key).first()
    if payment is None:
        return None
    if payment.booking_id != booking_id:
        raise PaymentConflict("This idempotency key is already assigned to another payment.")
    if payment.payment_method != payment_method:
        raise PaymentConflict(
            "This idempotency key was already used with a different payment method."
        )
    if not Booking.objects.filter(
        pk=payment.booking_id,
        customer_id=customer_id,
    ).exists():
        raise PaymentConflict("The payment does not belong to this customer.")
    return payment


def create_simulated_payment(
    *,
    customer,
    booking_id,
    payment_method,
    idempotency_key,
    request=None,
):
    if not idempotency_key or len(idempotency_key) > 100:
        raise ValidationError(
            {"Idempotency-Key": "Provide a key between 1 and 100 characters."}
        )

    try:
        with transaction.atomic():
            existing = _get_idempotent_payment(
                key=idempotency_key,
                booking_id=booking_id,
                customer_id=customer.pk,
                payment_method=payment_method,
            )
            if existing:
                return existing, False

            booking_snapshot = get_object_or_404(
                Booking.objects.filter(customer_id=customer.pk),
                pk=booking_id,
            )
            Reservation.objects.select_for_update().get(
                pk=booking_snapshot.reservation_id
            )
            booking = get_object_or_404(
                Booking.objects.select_for_update(),
                pk=booking_id,
                customer_id=customer.pk,
            )
            if booking.status != "PENDING":
                raise PaymentConflict("Only pending bookings can be paid.")
            if booking.final_amount <= 0:
                raise ValidationError(
                    {"booking_id": "No payment is required for a zero-value booking."}
                )
            if Payment.objects.filter(
                booking_id=booking.pk,
                status="SUCCESS",
            ).exists():
                raise PaymentConflict("This booking already has a successful payment.")

            now = timezone.now()
            payment = Payment.objects.create(
                booking_id=booking.pk,
                transaction_reference=f"PAY-{uuid4().hex.upper()}",
                idempotency_key=idempotency_key,
                amount=booking.final_amount,
                payment_method=payment_method,
                status="SUCCESS",
                failure_reason=None,
                paid_at=now,
                created_at=now,
            )
            confirm_paid_booking(booking=booking, now=now, request=request)
            record_audit_log(
                actor=customer,
                action="PAYMENT_SUCCEEDED",
                entity_type="PAYMENT",
                entity_id=payment.pk,
                request=request,
                new_values={
                    "booking_id": booking.pk,
                    "amount": str(payment.amount),
                    "status": payment.status,
                },
            )
            return payment, True
    except IntegrityError as exc:
        existing = _get_idempotent_payment(
            key=idempotency_key,
            booking_id=booking_id,
            customer_id=customer.pk,
            payment_method=payment_method,
        )
        if existing:
            return existing, False
        raise


def get_customer_payment(*, customer_id, payment_id):
    customer_booking_ids = Booking.objects.filter(
        customer_id=customer_id
    ).values_list("id", flat=True)
    return get_object_or_404(
        Payment.objects.filter(booking_id__in=customer_booking_ids),
        pk=payment_id,
    )
