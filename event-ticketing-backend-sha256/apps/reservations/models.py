from django.db import models


class Reservation(models.Model):
    customer_id = models.BigIntegerField()
    event_id = models.BigIntegerField()
    reservation_reference = models.CharField(max_length=50)
    status = models.CharField(max_length=20, default="ACTIVE")
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "reservations"


class ReservationSeat(models.Model):
    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.DO_NOTHING,
        db_column="reservation_id",
        related_name="reservation_seats",
    )
    event_seat = models.ForeignKey(
        "events.EventSeat",
        on_delete=models.DO_NOTHING,
        db_column="event_seat_id",
        related_name="reservation_seats",
    )
    active_event_seat_id = models.BigIntegerField(null=True, blank=True, unique=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "reservation_seats"
