from django.db import models
from django.conf import settings


class EventCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "event_categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Event(models.Model):
    organiser_id = models.BigIntegerField()
    category = models.ForeignKey(
        EventCategory,
        on_delete=models.DO_NOTHING,
        db_column="category_id",
        related_name="events",
    )
    venue = models.ForeignKey(
        "venues.Venue",
        on_delete=models.DO_NOTHING,
        db_column="venue_id",
        related_name="events",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    banner_image = models.CharField(max_length=500, null=True, blank=True)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    booking_start = models.DateTimeField()
    booking_end = models.DateTimeField()
    status = models.CharField(max_length=20)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "events"

    def __str__(self):
        return self.title


class TicketCategory(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.DO_NOTHING,
        db_column="event_id",
        related_name="ticket_categories",
    )
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_quantity = models.IntegerField()
    sale_start = models.DateTimeField()
    sale_end = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "ticket_categories"

    def __str__(self):
        return f"{self.event.title}: {self.name}"


class EventSeat(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.DO_NOTHING,
        db_column="event_id",
        related_name="event_seats",
    )
    seat = models.ForeignKey(
        "venues.Seat",
        on_delete=models.DO_NOTHING,
        db_column="seat_id",
        related_name="event_seats",
    )
    status = models.CharField(max_length=20, default="AVAILABLE")
    current_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "event_seats"


class EventStaff(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.DO_NOTHING,
        db_column="event_id",
        related_name="staff_assignments",
    )
    staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_column="staff_id",
        related_name="event_assignments",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_column="assigned_by_id",
        related_name="staff_assignments_created",
    )
    assigned_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = "event_staff"
