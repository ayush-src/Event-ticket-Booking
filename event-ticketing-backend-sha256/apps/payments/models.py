from django.db import models


class Payment(models.Model):
    booking_id = models.BigIntegerField()
    transaction_reference = models.CharField(max_length=100)
    idempotency_key = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=30)
    status = models.CharField(max_length=20)
    failure_reason = models.TextField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "payments"
