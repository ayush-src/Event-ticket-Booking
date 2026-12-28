from apps.bookings.models import Booking
from apps.payments.models import Payment


def customer_payments(customer_id):
    customer_booking_ids = Booking.objects.filter(
        customer_id=customer_id
    ).values_list("id", flat=True)
    return Payment.objects.filter(
        booking_id__in=customer_booking_ids
    ).order_by("-created_at", "-id")
