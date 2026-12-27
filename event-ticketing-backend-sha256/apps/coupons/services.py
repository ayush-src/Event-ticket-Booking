from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_audit_log
from apps.bookings.pricing import coupon_usage_reserved_count
from apps.coupons.models import Coupon
from apps.events.models import Event


def organiser_coupons(user):
    queryset = Coupon.objects.all()
    if user.role.name.upper() in {"ADMIN", "ADMINISTRATOR"}:
        return queryset.order_by("code", "id")
    owned_event_ids = Event.objects.filter(
        organiser_id=user.pk
    ).values_list("id", flat=True)
    return queryset.filter(event_id__in=owned_event_ids).order_by("code", "id")


def _validate_coupon_event(*, user, event_id):
    is_admin = user.role.name.upper() in {"ADMIN", "ADMINISTRATOR"}
    if event_id is None:
        if not is_admin:
            raise ValidationError(
                {"event_id": "Organisers must associate a coupon with their event."}
            )
        return
    queryset = Event.objects.all() if is_admin else Event.objects.filter(
        organiser_id=user.pk
    )
    get_object_or_404(queryset, pk=event_id)


def create_coupon(*, user, data, request=None):
    event_id = data.get("event_id")
    _validate_coupon_event(user=user, event_id=event_id)
    try:
        with transaction.atomic():
            coupon = Coupon.objects.create(**data)
            record_audit_log(
                actor=user,
                action="COUPON_CREATED",
                entity_type="COUPON",
                entity_id=coupon.pk,
                request=request,
                new_values={
                    "code": coupon.code,
                    "event_id": coupon.event_id,
                    "is_active": coupon.is_active,
                },
            )
            return coupon
    except IntegrityError as exc:
        raise ValidationError({"code": "A coupon with this code already exists."}) from exc


def update_coupon(*, user, coupon_id, data, request=None):
    with transaction.atomic():
        coupon = get_object_or_404(
            Coupon.objects.select_for_update(),
            pk=coupon_id,
        )
        _validate_coupon_event(user=user, event_id=coupon.event_id)
        if "event_id" in data:
            _validate_coupon_event(user=user, event_id=data["event_id"])
        usage_limit = data.get("usage_limit", coupon.usage_limit)
        if usage_limit is not None and usage_limit < (
            coupon.used_count + coupon_usage_reserved_count(coupon.pk, timezone.now())
        ):
            raise ValidationError(
                {
                    "usage_limit": (
                        "The limit cannot be lower than prior and pending redemptions."
                    )
                }
            )

        old_values = {
            "code": coupon.code,
            "is_active": coupon.is_active,
            "valid_until": coupon.valid_until.isoformat(),
        }
        for field, value in data.items():
            setattr(coupon, field, value)
        try:
            coupon.save(update_fields=list(data))
        except IntegrityError as exc:
            raise ValidationError(
                {"code": "A coupon with this code already exists."}
            ) from exc

        record_audit_log(
            actor=user,
            action="COUPON_UPDATED",
            entity_type="COUPON",
            entity_id=coupon.pk,
            request=request,
            old_values=old_values,
            new_values={
                "code": coupon.code,
                "is_active": coupon.is_active,
                "valid_until": coupon.valid_until.isoformat(),
            },
        )
        return coupon
