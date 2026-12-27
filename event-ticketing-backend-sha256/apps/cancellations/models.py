from django.db import models


class Cancellation(models.Model):
    booking_id = models.BigIntegerField()
    cancelled_by_id = models.BigIntegerField()
    reason = models.TextField()
    cancellation_status = models.CharField(max_length=20)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2)
    cancelled_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "cancellations"


class Refund(models.Model):
    cancellation_id = models.BigIntegerField()
    payment_id = models.BigIntegerField()
    refund_reference = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "refunds"
