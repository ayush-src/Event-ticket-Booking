from django.db import models


class Venue(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, null=True, blank=True)
    country = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20, null=True, blank=True)
    total_capacity = models.IntegerField()
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "venues"

    def __str__(self):
        return self.name


class Section(models.Model):
    venue = models.ForeignKey(
        Venue,
        on_delete=models.DO_NOTHING,
        db_column="venue_id",
        related_name="sections",
    )
    name = models.CharField(max_length=100)
    section_type = models.CharField(max_length=30)
    capacity = models.IntegerField()
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "sections"
        ordering = ["name", "id"]

    def __str__(self):
        return f"{self.venue.name}: {self.name}"


class Seat(models.Model):
    section = models.ForeignKey(
        Section,
        on_delete=models.DO_NOTHING,
        db_column="section_id",
        related_name="seats",
    )
    row_label = models.CharField(max_length=10)
    seat_number = models.CharField(max_length=10)
    seat_type = models.CharField(max_length=30)
    is_accessible = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "seats"
        ordering = ["row_label", "seat_number", "id"]

    def __str__(self):
        return f"{self.section.name} {self.row_label}-{self.seat_number}"
