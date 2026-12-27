from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.selectors import user_notifications
from apps.notifications.serializers import NotificationSerializer
from apps.notifications.services import (
    mark_all_notifications_read,
    mark_notification_read,
    unread_notification_count,
)


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        unread_only = request.query_params.get("unread")
        if unread_only not in {None, "true", "false"}:
            return Response(
                {"unread": "Use true or false."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        notifications = user_notifications(
            request.user.pk,
            unread_only=unread_only == "true",
        )
        return Response(NotificationSerializer(notifications, many=True).data)


class NotificationUnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"unread_count": unread_notification_count(request.user.pk)})


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        notification = mark_notification_read(
            user_id=request.user.pk,
            notification_id=pk,
        )
        return Response(NotificationSerializer(notification).data)


class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        updated = mark_all_notifications_read(user_id=request.user.pk)
        return Response({"updated_count": updated})
