from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.bookings.models import Booking
from apps.coupons.models import CouponRedemption
from apps.coupons.selectors import coupon_by_code
from apps.events.models import Event, TicketCategory
from apps.reservations.models import Reservation, ReservationSeat

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _configured_rate(name):
    rate = Decimal(str(getattr(settings, name, ZERO)))
    if not rate.is_finite() or not ZERO <= rate <= Decimal("1"):
        raise ValidationError(
            {"configuration": f"{name} must be a decimal rate from 0 to 1."}
        )
    return rate


def _allocate_amount(amount, weights):
    amount_cents = int(_money(amount) * 100)
    total_weight = sum(weights)
    if not weights or total_weight == 0:
        return [0 for _ in weights]

    shares = []
    remainders = []
    for weight in weights:
        share, remainder = divmod(amount_cents * weight, total_weight)
        shares.append(share)
        remainders.append(remainder)

    remaining_cents = amount_cents - sum(shares)
    order = sorted(
        range(len(weights)),
        key=lambda index: (-remainders[index], index),
    )
    for index in order[:remaining_cents]:
        shares[index] += 1
    return shares


def calculate_booking_totals(*, line_items, discount, tax_rate, service_fee_rate):
    subtotal = _money(
        sum((item["unit_price"] for item in line_items), ZERO)
    )
    if discount < ZERO or discount > subtotal:
        raise ValidationError({"discount_amount": "Discount must be within the subtotal."})
    net_amount = subtotal - discount
    tax_amount = _money(net_amount * tax_rate)
    service_fee = _money(net_amount * service_fee_rate)

    discount_shares = _allocate_amount(
        discount,
        [int(_money(item["unit_price"]) * 100) for item in line_items],
    )
    tax_bases = [
        _money(item["unit_price"]) - Decimal(share) / 100
        for item, share in zip(line_items, discount_shares)
    ]
    tax_shares = _allocate_amount(
        tax_amount,
        [int(base * 100) for base in tax_bases],
    )
    for item, discount_share, tax_share in zip(
        line_items,
        discount_shares,
        tax_shares,
    ):
        item["tax_amount"] = Decimal(tax_share) / 100

    return {
        "subtotal": subtotal,
        "discount_amount": discount,
        "tax_amount": tax_amount,
        "service_fee": service_fee,
        "final_amount": _money(net_amount + tax_amount + service_fee),
    }


def _coupon_discount(*, coupon_code, reservation, subtotal, now, lock):
    if not coupon_code:
        return None, ZERO

    coupon = coupon_by_code(coupon_code, lock=lock)
    if coupon is None:
        raise ValidationError({"coupon_code": "This coupon code does not exist."})
    if (
        not coupon.is_active
        or coupon.valid_from > now
        or coupon.valid_until < now
        or (coupon.event_id is not None and coupon.event_id != reservation.event_id)
    ):
        raise ValidationError({"coupon_code": "This coupon is not valid for this event."})
    if subtotal < coupon.minimum_amount:
        raise ValidationError(
            {
                "coupon_code": (
                    f"The minimum ticket amount for this coupon is "
                    f"{coupon.minimum_amount}."
                )
            }
        )

    if coupon.usage_limit is not None:
        pending_bookings = coupon_usage_reserved_count(coupon.pk, now)
        if coupon.used_count + pending_bookings >= coupon.usage_limit:
            raise ValidationError({"coupon_code": "This coupon has reached its usage limit."})

    if coupon.discount_type == "PERCENTAGE":
        discount = _money(subtotal * coupon.discount_value / Decimal("100"))
    else:
        discount = coupon.discount_value
    if coupon.maximum_discount is not None:
        discount = min(discount, coupon.maximum_discount)
    return coupon, min(_money(discount), subtotal)


def build_price_quote(
    *,
    customer_id,
    reservation_id,
    coupon_code=None,
    now=None,
    lock=False,
):
    now = now or timezone.now()
    reservations = Reservation.objects.all()
    if lock:
        reservations = reservations.select_for_update()
    reservation = get_object_or_404(
        reservations,
        pk=reservation_id,
        customer_id=customer_id,
    )
    if reservation.status != "ACTIVE" or reservation.expires_at <= now:
        raise ValidationError(
            {"reservation_id": "The reservation is no longer active."}
        )

    event = get_object_or_404(Event, pk=reservation.event_id)
    if (
        event.status != "PUBLISHED"
        or event.start_datetime <= now
        or not event.booking_start <= now <= event.booking_end
    ):
        raise ValidationError(
            {"reservation_id": "The event is no longer accepting bookings."}
        )

    reservation_seats = ReservationSeat.objects.filter(reservation=reservation)
    if lock:
        reservation_seats = reservation_seats.select_for_update()
    seats = list(
        reservation_seats.select_related(
            "event_seat__seat__section"
        ).order_by("event_seat_id")
    )
    if not seats or any(
        row.active_event_seat_id != row.event_seat_id
        or row.event_seat.status != "HELD"
        or row.event_seat.seat.is_blocked
        for row in seats
    ):
        raise ValidationError(
            {"reservation_id": "The reservation no longer holds all of its seats."}
        )

    categories = {
        category.name.upper(): category
        for category in TicketCategory.objects.filter(
            event_id=event.pk,
            is_active=True,
            sale_start__lte=now,
            sale_end__gte=now,
        )
    }
    line_items = []
    for row in seats:
        section_type = row.event_seat.seat.section.section_type.upper()
        category = categories.get(section_type)
        if category is None:
            raise ValidationError(
                {
                    "reservation_id": (
                        "One or more seats are outside their ticket sale window."
                    )
                }
            )
        line_items.append(
            {
                "event_seat_id": row.event_seat_id,
                "ticket_category_id": category.pk,
                "unit_price": _money(row.event_seat.current_price),
            }
        )

    subtotal = _money(sum((item["unit_price"] for item in line_items), ZERO))
    coupon, discount = _coupon_discount(
        coupon_code=coupon_code,
        reservation=reservation,
        subtotal=subtotal,
        now=now,
        lock=lock,
    )
    tax_rate = _configured_rate("TICKET_TAX_RATE")
    service_fee_rate = _configured_rate("TICKET_SERVICE_FEE_RATE")
    totals = calculate_booking_totals(
        line_items=line_items,
        discount=discount,
        tax_rate=tax_rate,
        service_fee_rate=service_fee_rate,
    )

    return {
        "reservation": reservation,
        "event": event,
        "items": line_items,
        **totals,
        "coupon": coupon,
        "expires_at": reservation.expires_at,
    }


def coupon_usage_reserved_count(coupon_id, now):
    active_reservation_ids = Reservation.objects.filter(
        status="ACTIVE",
        expires_at__gt=now,
    ).values_list("id", flat=True)
    pending_booking_ids = Booking.objects.filter(
        status="PENDING",
        reservation_id__in=active_reservation_ids,
    ).values_list("id", flat=True)
    return CouponRedemption.objects.filter(
        coupon_id=coupon_id,
        status="PENDING",
        booking_id__in=pending_booking_ids,
    ).count()
