from apps.bookings.models import Booking, BookingSeat


def customer_bookings(customer_id):
    return Booking.objects.filter(customer_id=customer_id).select_related(
        "event__venue"
    ).order_by("-created_at", "-id")


def booking_queryset():
    return Booking.objects.select_related("event__venue")


def booking_seats(booking_id):
    return BookingSeat.objects.filter(booking_id=booking_id).order_by("id")
