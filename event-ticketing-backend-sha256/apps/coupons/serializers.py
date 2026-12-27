from rest_framework import serializers

from apps.coupons.models import Coupon


class CouponValidationSerializer(serializers.Serializer):
    reservation_id = serializers.IntegerField(min_value=1)
    coupon_code = serializers.CharField(max_length=50, trim_whitespace=True)


class CouponSerializer(serializers.ModelSerializer):
    event_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
    )

    class Meta:
        model = Coupon
        fields = [
            "id",
            "event_id",
            "code",
            "discount_type",
            "discount_value",
            "minimum_amount",
            "maximum_discount",
            "usage_limit",
            "used_count",
            "valid_from",
            "valid_until",
            "is_active",
        ]
        read_only_fields = ["id", "used_count"]

    def validate_code(self, value):
        normalized = value.strip().upper()
        queryset = Coupon.objects.filter(code__iexact=normalized)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A coupon with this code already exists.")
        return normalized

    def validate_discount_type(self, value):
        value = value.upper()
        if value not in {"PERCENTAGE", "FIXED_AMOUNT"}:
            raise serializers.ValidationError(
                "Use PERCENTAGE or FIXED_AMOUNT."
            )
        return value

    def validate_discount_value(self, value):
        if value <= 0:
            raise serializers.ValidationError("The discount must be greater than zero.")
        return value

    def validate_usage_limit(self, value):
        if value is not None and value < 1:
            raise serializers.ValidationError("The usage limit must be positive.")
        return value

    def validate(self, attrs):
        valid_from = attrs.get(
            "valid_from",
            getattr(self.instance, "valid_from", None),
        )
        valid_until = attrs.get(
            "valid_until",
            getattr(self.instance, "valid_until", None),
        )
        if valid_from and valid_until and valid_until <= valid_from:
            raise serializers.ValidationError(
                {"valid_until": "The coupon must expire after it becomes valid."}
            )

        discount_type = attrs.get(
            "discount_type",
            getattr(self.instance, "discount_type", None),
        )
        discount_value = attrs.get(
            "discount_value",
            getattr(self.instance, "discount_value", None),
        )
        if (
            discount_type == "PERCENTAGE"
            and discount_value is not None
            and discount_value > 100
        ):
            raise serializers.ValidationError(
                {"discount_value": "A percentage discount cannot exceed 100."}
            )

        minimum_amount = attrs.get(
            "minimum_amount",
            getattr(self.instance, "minimum_amount", 0),
        )
        if minimum_amount < 0:
            raise serializers.ValidationError(
                {"minimum_amount": "The minimum amount cannot be negative."}
            )

        maximum_discount = attrs.get(
            "maximum_discount",
            getattr(self.instance, "maximum_discount", None),
        )
        if maximum_discount is not None and maximum_discount < 0:
            raise serializers.ValidationError(
                {"maximum_discount": "The maximum discount cannot be negative."}
            )

        usage_limit = attrs.get(
            "usage_limit",
            getattr(self.instance, "usage_limit", None),
        )
        if (
            usage_limit is not None
            and self.instance
            and usage_limit < self.instance.used_count
        ):
            raise serializers.ValidationError(
                {"usage_limit": "The limit cannot be lower than prior redemptions."}
            )
        return attrs
