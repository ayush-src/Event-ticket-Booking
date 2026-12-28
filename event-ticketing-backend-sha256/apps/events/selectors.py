from django.db.models import (
    Case,
    Count,
    IntegerField,
    Prefetch,
    Q,
    Value,
    When,
)
from django.utils import timezone

from apps.bookings.models import Booking, BookingSeat
from apps.events.models import Event, EventCategory, EventSeat, EventStaff, TicketCategory


def get_event_categories():
    return (
        EventCategory.objects.filter(events__status="PUBLISHED")
        .distinct()
        .order_by("name", "id")
    )


def get_discoverable_events(*, title=None, category=None, city=None, event_date=None):
    queryset = Event.objects.filter(status="PUBLISHED").select_related(
        "category", "venue"
    )

    if title:
        queryset = queryset.filter(title__icontains=title)
    if category:
        if category.isdecimal():
            queryset = queryset.filter(category_id=int(category))
        else:
            queryset = queryset.filter(category__name__iexact=category)
    if city:
        queryset = queryset.filter(venue__city__icontains=city)
    if event_date:
        queryset = queryset.filter(start_datetime__date=event_date)

    return queryset.order_by("start_datetime", "id")


def get_event_detail_queryset():
    ticket_categories = TicketCategory.objects.filter(is_active=True).order_by(
        "base_price", "id"
    )
    return get_discoverable_events().prefetch_related(
        Prefetch("ticket_categories", queryset=ticket_categories)
    )


def get_recommended_events(user):
    confirmed_bookings = Booking.objects.filter(
        customer_id=user.pk,
        status="CONFIRMED",
    )
    category_history = list(
        confirmed_bookings.values("event__category_id")
        .annotate(booking_count=Count("id"))
        .order_by("-booking_count", "event__category_id")
    )
    booked_event_ids = confirmed_bookings.values_list("event_id", flat=True)

    queryset = get_discoverable_events().filter(
        start_datetime__gte=timezone.now()
    ).exclude(id__in=booked_event_ids)

    if not category_history:
        return queryset.order_by("start_datetime", "id")

    category_score = Case(
        *[
            When(category_id=item["event__category_id"], then=Value(item["booking_count"]))
            for item in category_history
        ],
        default=Value(0),
        output_field=IntegerField(),
    )
    return queryset.annotate(_history_score=category_score).order_by(
        "-_history_score", "start_datetime", "id"
    )


def get_organiser_events(user):
    return Event.objects.filter(organiser_id=user.pk).select_related(
        "category", "venue"
    ).order_by("-created_at", "-id")


def get_event_seat_map(event_id):
    return (
        EventSeat.objects.filter(event_id=event_id)
        .select_related("seat__section")
        .order_by("seat__section__name", "seat__row_label", "seat__seat_number")
    )


def get_saleable_ticket_category_names(event_id, now):
    return {
        category.name.upper()
        for category in TicketCategory.objects.filter(
            event_id=event_id,
            is_active=True,
            sale_start__lte=now,
            sale_end__gte=now,
        )
    }


def get_seat_suggestions(event_id, filters):
    now = timezone.now()
    saleable_section_types = get_saleable_ticket_category_names(event_id, now)
    queryset = get_event_seat_map(event_id).filter(
        status="AVAILABLE",
        seat__is_blocked=False,
        seat__section__section_type__in=saleable_section_types,
    )
    if filters.get("section_type"):
        queryset = queryset.filter(
            seat__section__section_type=filters["section_type"]
        )
    if filters.get("seat_type"):
        queryset = queryset.filter(seat__seat_type=filters["seat_type"])
    if filters.get("accessible") is not None:
        queryset = queryset.filter(seat__is_accessible=filters["accessible"])
    if filters.get("max_price") is not None:
        queryset = queryset.filter(current_price__lte=filters["max_price"])
    return queryset.order_by(
        "current_price",
        "seat__section__name",
        "seat__row_label",
        "seat__seat_number",
    )


def get_ticket_availability(event_id):
    available_by_section = dict(
        EventSeat.objects.filter(event_id=event_id)
        .values("seat__section__section_type")
        .annotate(
            available=Count(
                "id",
                filter=Q(status="AVAILABLE", seat__is_blocked=False),
            )
        )
        .values_list("seat__section__section_type", "available")
    )
    confirmed_booking_ids = Booking.objects.filter(
        event_id=event_id,
        status="CONFIRMED",
    ).values_list("id", flat=True)
    categories = TicketCategory.objects.filter(event_id=event_id, is_active=True)
    result = []
    now = timezone.now()
    for category in categories.order_by("base_price", "id"):
        sold = BookingSeat.objects.filter(
            booking_id__in=confirmed_booking_ids,
            ticket_category_id=category.pk,
        ).count()
        capacity_left = max(category.total_quantity - sold, 0)
        on_sale = category.sale_start <= now <= category.sale_end
        result.append(
            {
                "ticket_category_id": category.pk,
                "name": category.name,
                "available_seats": (
                    min(
                        available_by_section.get(category.name.upper(), 0),
                        capacity_left,
                    )
                    if on_sale
                    else 0
                ),
                "on_sale": on_sale,
                "base_price": category.base_price,
                "sale_start": category.sale_start,
                "sale_end": category.sale_end,
            }
        )
    return result


def get_event_staff(event_id):
    return EventStaff.objects.filter(event_id=event_id, is_active=True).select_related(
        "staff"
    ).order_by("staff__username")
