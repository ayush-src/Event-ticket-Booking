from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.notifications.models import Notification


def mark_notification_read(*, user_id, notification_id):
    with transaction.atomic():
        notification = get_object_or_404(
            Notification.objects.select_for_update(),
            pk=notification_id,
            user_id=user_id,
        )
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=["is_read"])
        return notification


def mark_all_notifications_read(*, user_id):
    return Notification.objects.filter(
        user_id=user_id,
        is_read=False,
    ).update(is_read=True)


def unread_notification_count(user_id):
    return Notification.objects.filter(user_id=user_id, is_read=False).count()
