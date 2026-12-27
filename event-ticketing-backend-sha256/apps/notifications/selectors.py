from apps.notifications.models import Notification


def user_notifications(user_id, *, unread_only=False):
    queryset = Notification.objects.filter(user_id=user_id)
    if unread_only:
        queryset = queryset.filter(is_read=False)
    return queryset.order_by("-created_at", "-id")
