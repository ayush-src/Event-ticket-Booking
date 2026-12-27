from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError

from apps.audit.models import AuditLog
from apps.bookings.models import Booking, BookingSeat
from apps.cancellations.models import Cancellation, Refund
from apps.events.models import Event, EventSeat, TicketCategory
from apps.payments.models import Payment


def record_audit_log(
    *,
    actor,
    action,
    entity_type,
    entity_id,
    request=None,
    old_values=None,
    new_values=None,
):
    AuditLog.objects.create(
        user_id=actor.pk if actor and actor.is_authenticated else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=old_values,
        new_values=new_values,
        ip_address=request.META.get("REMOTE_ADDR") if request else None,
        created_at=timezone.now(),
    )


def parse_report_dates(query_params):
    dates = {}
    for name in ("date_from", "date_to"):
        value = query_params.get(name)
        if value:
            parsed = parse_date(value)
            if parsed is None:
                raise ValidationError({name: "Use the YYYY-MM-DD date format."})
            dates[name] = parsed
    if (
        dates.get("date_from")
        and dates.get("date_to")
        and dates["date_from"] > dates["date_to"]
    ):
        raise ValidationError({"date_to": "Must be on or after date_from."})
    return dates


def _apply_dates(queryset, *, field, dates):
    if dates.get("date_from"):
        queryset = queryset.filter(**{f"{field}__date__gte": dates["date_from"]})
    if dates.get("date_to"):
        queryset = queryset.filter(**{f"{field}__date__lte": dates["date_to"]})
    return queryset


def report_bookings(user, *, dates=None):
    queryset = Booking.objects.all()
    if user.role.name.upper() not in {"ADMIN", "ADMINISTRATOR"}:
        queryset = queryset.filter(event__organiser_id=user.pk)
    return _apply_dates(
        queryset,
        field="booked_at",
        dates=dates or {},
    )


def report_sales(user, *, dates):
    bookings = _apply_dates(
        report_bookings(user, dates={}),
        field="booked_at",
        dates=dates,
    ).filter(status="CONFIRMED")
    return (
        bookings.values("event_id", "event__title")
        .annotate(
            booking_count=Count("id"),
            ticket_sales=Sum("total_ticket_amount"),
            discount_total=Sum("discount_amount"),
            tax_total=Sum("tax_amount"),
            service_fees=Sum("service_fee"),
            total_collected=Sum("final_amount"),
        )
        .order_by("event__title", "event_id")
    )


def report_cancellations_and_refunds(user, *, dates):
    booking_ids = report_bookings(user, dates={}).values_list("id", flat=True)
    cancellations = _apply_dates(
        Cancellation.objects.filter(booking_id__in=booking_ids),
        field="cancelled_at",
        dates=dates,
    )
    cancellation_ids = cancellations.values_list("id", flat=True)
    refunds = Refund.objects.filter(cancellation_id__in=cancellation_ids)
    return {
        "cancellation_count": cancellations.count(),
        "refund_amount": cancellations.aggregate(total=Sum("refund_amount"))["total"]
        or 0,
        "refund_count": refunds.count(),
        "pending_refund_count": refunds.filter(status="PENDING").count(),
        "pending_refund_amount": refunds.filter(status="PENDING").aggregate(
            total=Sum("amount")
        )["total"]
        or 0,
    }


def report_payment_failures(*, dates):
    all_payments = _apply_dates(
        Payment.objects.all(),
        field="created_at",
        dates=dates,
    )
    payments = _apply_dates(
        Payment.objects.filter(status="FAILED"),
        field="created_at",
        dates=dates,
    )
    total_count = all_payments.count()
    failure_count = payments.count()
    return {
        "payment_count": total_count,
        "failure_count": failure_count,
        "failure_rate_percentage": (
            round(failure_count * 100 / total_count, 2) if total_count else 0
        ),
        "failed_amount": payments.aggregate(total=Sum("amount"))["total"] or 0,
        "by_method": list(
            payments.values("payment_method")
            .annotate(failure_count=Count("id"), failed_amount=Sum("amount"))
            .order_by("payment_method")
        ),
    }


def report_booking_trends(user, *, dates):
    return list(
        _apply_dates(
            report_bookings(user, dates={}),
            field="created_at",
            dates=dates,
        )
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(
            booking_count=Count("id"),
            confirmed_count=Count("id", filter=Q(status="CONFIRMED")),
        )
        .order_by("day")
    )


def report_average_booking_value(user, *, dates):
    confirmed = _apply_dates(
        report_bookings(user, dates={}),
        field="booked_at",
        dates=dates,
    ).filter(status="CONFIRMED")
    result = confirmed.aggregate(
        average_booking_value=Avg("final_amount"),
        booking_count=Count("id"),
    )
    return {
        "average_booking_value": result["average_booking_value"] or 0,
        "booking_count": result["booking_count"],
    }


def event_occupancy(*, event_id):
    event = Event.objects.get(pk=event_id)
    counts = dict(
        EventSeat.objects.filter(event_id=event_id)
        .values("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )
    total = sum(counts.values())
    booked = counts.get("BOOKED", 0)
    return {
        "event_id": event.pk,
        "event_title": event.title,
        "total_seats": total,
        "booked_seats": booked,
        "held_seats": counts.get("HELD", 0),
        "available_seats": counts.get("AVAILABLE", 0),
        "blocked_seats": counts.get("BLOCKED", 0),
        "occupancy_percentage": round(booked * 100 / total, 2) if total else 0,
    }


def event_revenue_by_category(*, event_id):
    confirmed_booking_ids = Booking.objects.filter(
        event_id=event_id,
        status="CONFIRMED",
    ).values_list("id", flat=True)
    rows = list(
        BookingSeat.objects.filter(booking_id__in=confirmed_booking_ids)
        .values("ticket_category_id")
        .annotate(
            tickets_sold=Count("id"),
            ticket_revenue=Sum("unit_price"),
        )
        .order_by("ticket_category_id")
    )
    categories = {
        category.pk: category.name
        for category in TicketCategory.objects.filter(
            pk__in=[row["ticket_category_id"] for row in rows]
        )
    }
    return [
        {
            **row,
            "ticket_category": categories.get(row["ticket_category_id"]),
        }
        for row in rows
    ]


def audit_log_search(query_params):
    queryset = AuditLog.objects.all()
    user_id = query_params.get("user_id")
    entity_id = query_params.get("entity_id")
    for name, value in (("user_id", user_id), ("entity_id", entity_id)):
        if value:
            if not value.isdecimal():
                raise ValidationError({name: "Use a positive integer."})
            queryset = queryset.filter(**{name: int(value)})

    for name in ("action", "entity_type"):
        value = query_params.get(name)
        if value:
            queryset = queryset.filter(**{f"{name}__iexact": value.strip()})
    dates = parse_report_dates(query_params)
    return _apply_dates(queryset, field="created_at", dates=dates).order_by(
        "-created_at",
        "-id",
    )
