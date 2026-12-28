from django.db import models


class Notification(models.Model):
    user_id = models.BigIntegerField()
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=40)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "notifications"
