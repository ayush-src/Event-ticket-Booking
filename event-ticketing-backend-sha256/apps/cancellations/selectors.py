from apps.bookings.models import Booking
from apps.cancellations.models import Cancellation, Refund


def customer_refunds(customer_id):
    booking_ids = Booking.objects.filter(
        customer_id=customer_id
    ).values_list("id", flat=True)
    cancellation_ids = Cancellation.objects.filter(
        booking_id__in=booking_ids
    ).values_list("id", flat=True)
    return Refund.objects.filter(
        cancellation_id__in=cancellation_ids
    ).order_by("-created_at", "-id")
