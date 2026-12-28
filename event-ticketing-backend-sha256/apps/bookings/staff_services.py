from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.audit.services import record_audit_log
from apps.bookings.models import Booking, BookingSeat, CheckIn, Ticket
from apps.events.models import Event, EventSeat, EventStaff


def _assigned_event(*, staff_id, event_id):
    assignment = EventStaff.objects.filter(
        staff_id=staff_id,
        event_id=event_id,
        is_active=True,
    )
    if not assignment.exists():
        raise PermissionDenied("You are not assigned to this event.")
    return get_object_or_404(Event, pk=event_id)


def staff_events(staff_id):
    return Event.objects.filter(
        staff_assignments__staff_id=staff_id,
        staff_assignments__is_active=True,
    ).select_related("venue").distinct().order_by("start_datetime")


def _ticket_details(ticket):
    booking_seat = get_object_or_404(BookingSeat, pk=ticket.booking_seat_id)
    booking = get_object_or_404(
        Booking.objects.select_related("event"),
        pk=booking_seat.booking_id,
    )
    event_seat = get_object_or_404(
        EventSeat.objects.select_related("seat__section"),
        pk=booking_seat.event_seat_id,
    )
    return booking, booking_seat, event_seat


def _ticket_result(*, ticket, staff_id):
    booking, booking_seat, event_seat = _ticket_details(ticket)
    _assigned_event(staff_id=staff_id, event_id=booking.event_id)
    is_valid = ticket.status == "VALID" and booking.status == "CONFIRMED"
    return {
        "valid": is_valid,
        "reason": None if is_valid else "Ticket is not valid for entry.",
        "ticket_id": ticket.pk,
        "ticket_code": ticket.ticket_code,
        "ticket_status": ticket.status,
        "booking_reference": booking.booking_reference,
        "booking_status": booking.status,
        "event_id": booking.event_id,
        "event_title": booking.event.title,
        "section": event_seat.seat.section.name,
        "row_label": event_seat.seat.row_label,
        "seat_number": event_seat.seat.seat_number,
        "booking_seat_id": booking_seat.pk,
    }


def verify_ticket(*, staff_id, ticket_code):
    ticket = Ticket.objects.filter(ticket_code=ticket_code).first()
    if ticket is None:
        return {"valid": False, "reason": "Ticket code was not found."}
    return _ticket_result(ticket=ticket, staff_id=staff_id)


def check_in_ticket(*, staff, ticket_code, request=None):
    with transaction.atomic():
        ticket = get_object_or_404(
            Ticket.objects.select_for_update(),
            ticket_code=ticket_code,
        )
        details = _ticket_result(ticket=ticket, staff_id=staff.pk)
        now = timezone.now()
        status = "SUCCESS" if details["valid"] else "FAILED"
        check_in = CheckIn.objects.create(
            ticket_id=ticket.pk,
            staff_id=staff.pk,
            checked_in_at=now,
            status=status,
        )
        if status == "SUCCESS":
            ticket.status = "USED"
            ticket.save(update_fields=["status"])
        record_audit_log(
            actor=staff,
            action="TICKET_CHECKED_IN" if status == "SUCCESS" else "TICKET_CHECK_IN_FAILED",
            entity_type="TICKET",
            entity_id=ticket.pk,
            request=request,
            new_values={
                "check_in_id": check_in.pk,
                "status": status,
                "event_id": details["event_id"],
            },
        )
        return check_in, details


def lookup_staff_booking(*, staff_id, booking_reference):
    booking = get_object_or_404(
        Booking.objects.select_related("event__venue"),
        booking_reference=booking_reference,
    )
    _assigned_event(staff_id=staff_id, event_id=booking.event_id)
    return booking


def staff_check_ins(*, staff_id, event_id):
    _assigned_event(staff_id=staff_id, event_id=event_id)
    event_booking_ids = Booking.objects.filter(
        event_id=event_id
    ).values_list("id", flat=True)
    event_booking_seat_ids = BookingSeat.objects.filter(
        booking_id__in=event_booking_ids
    ).values_list("id", flat=True)
    event_ticket_ids = Ticket.objects.filter(
        booking_seat_id__in=event_booking_seat_ids
    ).values_list("id", flat=True)
    return CheckIn.objects.filter(
        ticket_id__in=event_ticket_ids
    ).order_by("-checked_in_at", "-id")
