from rest_framework import serializers

from apps.cancellations.models import Cancellation, Refund


class CancellationCreateSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000, trim_whitespace=True)


class CancellationPreviewSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    booking_reference = serializers.CharField()
    refund_percentage = serializers.IntegerField()
    refund_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    event_start = serializers.DateTimeField()
    eligible = serializers.BooleanField()


class CancellationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cancellation
        fields = [
            "id",
            "booking_id",
            "reason",
            "cancellation_status",
            "refund_amount",
            "cancelled_at",
        ]
        read_only_fields = fields


class RefundSerializer(serializers.ModelSerializer):
    class Meta:
        model = Refund
        fields = [
            "id",
            "cancellation_id",
            "refund_reference",
            "amount",
            "status",
            "processed_at",
            "created_at",
        ]
        read_only_fields = fields
