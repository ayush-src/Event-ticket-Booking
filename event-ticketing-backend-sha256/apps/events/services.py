from collections import Counter
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError

from apps.bookings.models import Booking, BookingSeat, Ticket
from apps.cancellations.models import Cancellation, Refund
from apps.coupons.models import CouponRedemption
from apps.events.models import Event, EventSeat, EventStaff, TicketCategory
from apps.notifications.models import Notification
from apps.payments.models import Payment
from apps.reservations.models import Reservation, ReservationSeat
from apps.venues.models import Seat


def parse_event_filters(query_params):
    filters = {}
    for name in ("title", "category", "city"):
        value = query_params.get(name)
        if value:
            value = value.strip()
            if value:
                filters[name] = value

    date_value = query_params.get("date")
    if date_value:
        event_date = parse_date(date_value)
        if event_date is None:
            raise ValidationError({"date": "Use the YYYY-MM-DD date format."})
        filters["event_date"] = event_date

    return filters


def parse_seat_suggestion_filters(query_params):
    filters = {}
    section_type = query_params.get("section_type")
    if section_type:
        section_type = section_type.strip().upper()
        if section_type not in {"VIP", "PREMIUM", "GENERAL"}:
            raise ValidationError(
                {"section_type": "Use VIP, PREMIUM, or GENERAL."}
            )
        filters["section_type"] = section_type

    seat_type = query_params.get("seat_type")
    if seat_type:
        seat_type = seat_type.strip().upper()
        if seat_type not in {"STANDARD", "PREMIUM", "VIP", "ACCESSIBLE"}:
            raise ValidationError(
                {"seat_type": "Use STANDARD, PREMIUM, VIP, or ACCESSIBLE."}
            )
        filters["seat_type"] = seat_type

    max_price = query_params.get("max_price")
    if max_price:
        try:
            price = Decimal(max_price)
        except InvalidOperation as exc:
            raise ValidationError(
                {"max_price": "Enter a valid non-negative price."}
            ) from exc
        if not price.is_finite() or price < 0:
            raise ValidationError(
                {"max_price": "Enter a valid non-negative price."}
            )
        filters["max_price"] = price

    accessible = query_params.get("accessible")
    if accessible is not None:
        if accessible.lower() not in {"true", "false"}:
            raise ValidationError({"accessible": "Use true or false."})
        filters["accessible"] = accessible.lower() == "true"
    return filters


def get_owned_event(*, user, event_id, lock=False):
    queryset = Event.objects.filter(organiser_id=user.pk)
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=event_id)


def publish_event(*, user, event_id):
    with transaction.atomic():
        event = get_owned_event(user=user, event_id=event_id, lock=True)
        now = timezone.now()
        if event.status not in {"DRAFT", "POSTPONED"}:
            raise ValidationError({"status": "Only draft or postponed events can publish."})
        if event.start_datetime <= now or event.end_datetime <= event.start_datetime:
            raise ValidationError({"start_datetime": "The event schedule is invalid."})
        if event.booking_end <= now or event.booking_end > event.start_datetime:
            raise ValidationError({"booking_end": "The booking window is invalid."})
        if not TicketCategory.objects.filter(event=event, is_active=True).exists():
            raise ValidationError(
                {"ticket_categories": "Add an active ticket category before publishing."}
            )
        if not EventSeat.objects.filter(event=event).exists():
            raise ValidationError(
                {"seats": "Generate the event's seat inventory before publishing."}
            )

        event.status = "PUBLISHED"
        event.published_at = now
        event.updated_at = now
        event.save(update_fields=["status", "published_at", "updated_at"])
        return event


def _event_customer_ids(event_id):
    booked_customers = Booking.objects.filter(
        event_id=event_id,
        status__in=["PENDING", "CONFIRMED"],
    ).values_list("customer_id", flat=True)
    holding_customers = Reservation.objects.filter(
        event_id=event_id,
        status="ACTIVE",
    ).values_list("customer_id", flat=True)
    return set(booked_customers).union(holding_customers)


def _notify_event_customers(*, event, notification_type, title, message, now):
    notifications = [
        Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            is_read=False,
            created_at=now,
        )
        for user_id in _event_customer_ids(event.pk)
    ]
    if notifications:
        Notification.objects.bulk_create(notifications)


def _release_active_reservations(*, event_id, now):
    reservations = list(
        Reservation.objects.select_for_update().filter(
            event_id=event_id,
            status="ACTIVE",
        )
    )
    reservation_ids = [reservation.pk for reservation in reservations]
    if not reservation_ids:
        return

    active_event_seat_ids = list(
        ReservationSeat.objects.filter(
            reservation_id__in=reservation_ids,
            active_event_seat_id__isnull=False,
        ).values_list("active_event_seat_id", flat=True)
    )
    if active_event_seat_ids:
        EventSeat.objects.filter(
            pk__in=active_event_seat_ids,
            status="HELD",
            seat__is_blocked=False,
        ).update(status="AVAILABLE", updated_at=now)
        EventSeat.objects.filter(
            pk__in=active_event_seat_ids,
            status="HELD",
            seat__is_blocked=True,
        ).update(status="BLOCKED", updated_at=now)
        ReservationSeat.objects.filter(
            reservation_id__in=reservation_ids,
            active_event_seat_id__isnull=False,
        ).update(active_event_seat_id=None)
    Reservation.objects.filter(pk__in=reservation_ids).update(
        status="RELEASED",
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


def postpone_event(*, user, event_id, changes):
    with transaction.atomic():
        event = get_owned_event(user=user, event_id=event_id, lock=True)
        if event.status != "PUBLISHED":
            raise ValidationError({"status": "Only published events can be postponed."})
        now = timezone.now()
        _notify_event_customers(
            event=event,
            notification_type="EVENT_POSTPONED",
            title=f"Event postponed: {event.title}"[:200],
            message=(
                f"{event.title} has been postponed. The new start time is "
                f"{changes['start_datetime'].isoformat()}."
            ),
            now=now,
        )
        _release_active_reservations(event_id=event.pk, now=now)
        event.start_datetime = changes["start_datetime"]
        event.end_datetime = changes["end_datetime"]
        event.booking_start = changes["booking_start"]
        event.booking_end = changes["booking_end"]
        event.status = "POSTPONED"
        event.updated_at = now
        event.save(
            update_fields=[
                "start_datetime",
                "end_datetime",
                "booking_start",
                "booking_end",
                "status",
                "updated_at",
            ]
        )
        return event


def update_ticket_category(serializer):
    with transaction.atomic():
        category = get_object_or_404(
            TicketCategory.objects.select_for_update().select_related("event"),
            pk=serializer.instance.pk,
            event__organiser_id=serializer.context["request"].user.pk,
        )
        old_price = category.base_price
        serializer.instance = category
        updated_category = serializer.save()
        if updated_category.base_price != old_price:
            EventSeat.objects.filter(
                event=updated_category.event,
                seat__section__section_type__iexact=updated_category.name,
                status="AVAILABLE",
            ).update(
                current_price=updated_category.base_price,
                updated_at=timezone.now(),
            )
        return updated_category


def cancel_event(*, user, event_id):
    with transaction.atomic():
        event = get_owned_event(user=user, event_id=event_id, lock=True)
        if event.status in {"CANCELLED", "COMPLETED"}:
            raise ValidationError({"status": "This event can no longer be cancelled."})

        list(
            Reservation.objects.select_for_update()
            .filter(event_id=event.pk, status__in=["ACTIVE", "CONFIRMED"])
            .order_by("id")
        )
        bookings = list(
            Booking.objects.select_for_update()
            .filter(event_id=event.pk, status__in=["PENDING", "CONFIRMED"])
            .order_by("id")
        )
        successful_payments = {}
        for booking in bookings:
            if booking.status == "CONFIRMED":
                payments = list(
                    Payment.objects.select_for_update().filter(
                        booking_id=booking.pk,
                        status="SUCCESS",
                    )
                )
                if len(payments) > 1:
                    raise ValidationError(
                        {
                            "payments": (
                                "The event cannot be cancelled automatically because "
                                "a booking has multiple successful payments."
                            )
                        }
                    )
                payment = payments[0] if payments else None
                if payment:
                    existing_cancellation = Cancellation.objects.filter(
                        booking_id=booking.pk
                    ).first()
                    existing_refund = Refund.objects.filter(
                        payment_id=payment.pk
                    ).first()
                    if existing_refund and (
                        existing_cancellation is None
                        or existing_refund.cancellation_id != existing_cancellation.pk
                    ):
                        raise ValidationError(
                            {
                                "payments": (
                                    "A successful payment already has a refund "
                                    "request associated with another cancellation."
                                )
                            }
                        )
                successful_payments[booking.pk] = payment

        now = timezone.now()
        _notify_event_customers(
            event=event,
            notification_type="EVENT_CANCELLED",
            title=f"Event cancelled: {event.title}"[:200],
            message=f"{event.title} has been cancelled. Refund requests are queued.",
            now=now,
        )
        _release_active_reservations(event_id=event.pk, now=now)

        for booking in bookings:
            if booking.status == "CONFIRMED":
                payment = successful_payments[booking.pk]
                refund_amount = payment.amount if payment else 0
                cancellation, _ = Cancellation.objects.get_or_create(
                    booking_id=booking.pk,
                    defaults={
                        "cancelled_by_id": user.pk,
                        "reason": "Event cancelled by the organiser.",
                        "cancellation_status": "APPROVED",
                        "refund_amount": refund_amount,
                        "cancelled_at": now,
                    },
                )
                if payment:
                    Refund.objects.get_or_create(
                        cancellation_id=cancellation.pk,
                        defaults={
                            "payment_id": payment.pk,
                            "refund_reference": f"EVT-{uuid4().hex.upper()}",
                            "amount": payment.amount,
                            "status": "PENDING",
                            "processed_at": None,
                            "created_at": now,
                        },
                    )
            booking_seat_ids = BookingSeat.objects.filter(
                booking_id=booking.pk
            ).values_list("id", flat=True)
            Ticket.objects.filter(
                booking_seat_id__in=booking_seat_ids,
                status="VALID",
            ).update(status="CANCELLED")
            CouponRedemption.objects.filter(
                booking_id=booking.pk,
                status="PENDING",
            ).update(status="RELEASED", updated_at=now)
            booking.status = "CANCELLED"
            booking.save(update_fields=["status"])

        event.status = "CANCELLED"
        event.updated_at = now
        event.save(update_fields=["status", "updated_at"])
        return event


def generate_event_seats(*, user, event_id):
    try:
        with transaction.atomic():
            event = get_owned_event(user=user, event_id=event_id, lock=True)
            if event.status != "DRAFT":
                raise ValidationError(
                    {"status": "Seat inventory can only be generated for a draft event."}
                )
            if EventSeat.objects.filter(event=event).exists():
                raise ValidationError(
                    {"seats": "Seat inventory has already been generated."}
                )

            venue_seats = list(
                Seat.objects.filter(section__venue_id=event.venue_id)
                .select_related("section")
                .order_by("id")
            )
            if not venue_seats:
                raise ValidationError(
                    {"seats": "The selected venue has no configured seats."}
                )

            ticket_categories = {
                category.name.upper(): category
                for category in TicketCategory.objects.filter(
                    event=event,
                    is_active=True,
                )
            }
            seat_counts = Counter(seat.section.section_type.upper() for seat in venue_seats)
            missing = sorted(set(seat_counts) - set(ticket_categories))
            if missing:
                raise ValidationError(
                    {
                        "ticket_categories": (
                            "Create active ticket categories named for each section "
                            f"type before generating seats: {', '.join(missing)}."
                        )
                    }
                )
            over_capacity = [
                section_type
                for section_type, count in seat_counts.items()
                if count > ticket_categories[section_type].total_quantity
            ]
            if over_capacity:
                raise ValidationError(
                    {
                        "ticket_categories": (
                            "Ticket quantity is less than the venue seat count for: "
                            f"{', '.join(sorted(over_capacity))}."
                        )
                    }
                )

            now = timezone.now()
            event_seats = [
                EventSeat(
                    event=event,
                    seat=seat,
                    status="BLOCKED" if seat.is_blocked else "AVAILABLE",
                    current_price=ticket_categories[
                        seat.section.section_type.upper()
                    ].base_price,
                    created_at=now,
                    updated_at=now,
                )
                for seat in venue_seats
            ]
            EventSeat.objects.bulk_create(event_seats)
            return EventSeat.objects.filter(event=event).select_related(
                "seat__section"
            ).order_by("seat__section__name", "seat__row_label", "seat__seat_number")
    except IntegrityError as exc:
        raise ValidationError(
            {"seats": "Event seat inventory conflicts with existing seat records."}
        ) from exc


def update_event_seat(*, user, event_id, event_seat_id, new_status):
    with transaction.atomic():
        event = get_owned_event(user=user, event_id=event_id, lock=True)
        event_seat = get_object_or_404(
            EventSeat.objects.select_for_update().select_related("seat"),
            pk=event_seat_id,
            event=event,
        )
        if new_status not in {"AVAILABLE", "BLOCKED"}:
            raise ValidationError({"status": "A seat can only be blocked or unblocked."})
        if event_seat.status not in {"AVAILABLE", "BLOCKED"}:
            raise ValidationError(
                {"status": "A held or booked seat cannot be changed."}
            )
        if new_status == "AVAILABLE" and event_seat.seat.is_blocked:
            raise ValidationError(
                {"status": "The venue seat itself is blocked and cannot be made available."}
            )
        event_seat.status = new_status
        event_seat.updated_at = timezone.now()
        event_seat.save(update_fields=["status", "updated_at"])
        return event_seat


def assign_event_staff(*, user, event_id, staff):
    with transaction.atomic():
        event = get_owned_event(user=user, event_id=event_id, lock=True)
        assignment, _ = EventStaff.objects.update_or_create(
            event=event,
            staff=staff,
            defaults={
                "assigned_by": user,
                "assigned_at": timezone.now(),
                "is_active": True,
            },
        )
        return assignment


def remove_event_staff(*, user, event_id, staff_id):
    with transaction.atomic():
        event = get_owned_event(user=user, event_id=event_id, lock=True)
        assignment = get_object_or_404(
            EventStaff.objects.select_for_update(),
            event=event,
            staff_id=staff_id,
            is_active=True,
        )
        assignment.is_active = False
        assignment.save(update_fields=["is_active"])
        return assignment
