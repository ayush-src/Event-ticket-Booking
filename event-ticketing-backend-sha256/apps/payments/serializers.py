from rest_framework import serializers

from apps.payments.models import Payment


class PaymentCreateSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField(min_value=1)
    payment_method = serializers.ChoiceField(
        choices=("CARD", "UPI", "NET_BANKING", "WALLET")
    )


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "booking_id",
            "transaction_reference",
            "amount",
            "payment_method",
            "status",
            "failure_reason",
            "paid_at",
            "created_at",
        ]
        read_only_fields = fields
