from rest_framework import serializers

from apps.audit.models import AuditLog
from apps.events.models import Event


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user_id",
            "action",
            "entity_type",
            "entity_id",
            "old_values",
            "new_values",
            "ip_address",
            "created_at",
        ]
        read_only_fields = fields


class AdminEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = [
            "id",
            "organiser_id",
            "title",
            "start_datetime",
            "end_datetime",
            "status",
            "created_at",
        ]
        read_only_fields = fields
