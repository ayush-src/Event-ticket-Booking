from django.db import models


class Booking(models.Model):
    customer_id = models.BigIntegerField()
    event = models.ForeignKey(
        "events.Event",
        on_delete=models.DO_NOTHING,
        db_column="event_id",
        related_name="bookings",
    )
    reservation_id = models.BigIntegerField()
    booking_reference = models.CharField(max_length=50)
    total_ticket_amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2)
    service_fee = models.DecimalField(max_digits=10, decimal_places=2)
    final_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20)
    booked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "bookings"


class BookingSeat(models.Model):
    booking_id = models.BigIntegerField()
    event_seat_id = models.BigIntegerField()
    ticket_category_id = models.BigIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "booking_seats"


class Ticket(models.Model):
    booking_seat_id = models.BigIntegerField()
    ticket_code = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, default="VALID")
    issued_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "tickets"


class CheckIn(models.Model):
    ticket_id = models.BigIntegerField()
    staff_id = models.BigIntegerField()
    checked_in_at = models.DateTimeField()
    status = models.CharField(max_length=20)

    class Meta:
        managed = False
        db_table = "check_ins"
