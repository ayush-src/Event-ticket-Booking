from django.db import transaction
from django.http import Http404
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.users.models import Role, User
from apps.users.selectors import (
    active_administrator_ids_for_update,
    admin_user_queryset,
    locked_user,
)


def revoke_refresh_tokens(user):
    outstanding_tokens = OutstandingToken.objects.filter(user=user)
    for token in outstanding_tokens:
        BlacklistedToken.objects.get_or_create(token=token)


def admin_user_list(*, role_name=None, account_status=None):
    queryset = admin_user_queryset()

    if role_name:
        role_name = role_name.strip()
        if not Role.objects.filter(name__iexact=role_name).exists():
            raise ValidationError({"role": "The requested role does not exist."})
        queryset = queryset.filter(role__name__iexact=role_name)

    if account_status:
        status_value = account_status.strip().lower()
        if status_value not in {"active", "suspended"}:
            raise ValidationError({"status": "Use 'active' or 'suspended'."})
        queryset = queryset.filter(is_active=status_value == "active")

    return queryset


def update_admin_user(serializer):
    user = serializer.instance
    current_role = user.role.name.upper()
    new_role = serializer.validated_data.get("role", user.role)
    role_changed = new_role.pk != user.role_id

    with transaction.atomic():
        if (
            user.is_active
            and current_role in {"ADMIN", "ADMINISTRATOR"}
            and role_changed
            and new_role.name.upper() not in {"ADMIN", "ADMINISTRATOR"}
        ):
            active_admin_ids = active_administrator_ids_for_update()
            if not any(pk != user.pk for pk in active_admin_ids):
                raise ValidationError(
                    {"role": "At least one active administrator must remain."}
                )

        updated_user = serializer.save()
        if role_changed:
            revoke_refresh_tokens(updated_user)
        return updated_user


def set_admin_user_status(*, user_id, actor, activate):
    with transaction.atomic():
        try:
            user = locked_user(user_id)
        except User.DoesNotExist as exc:
            raise Http404 from exc

        if not activate:
            if user.pk == actor.pk:
                raise ValidationError(
                    {"detail": "You cannot suspend your own account."}
                )

            if (
                user.is_active
                and user.role.name.upper() in {"ADMIN", "ADMINISTRATOR"}
                and len(active_administrator_ids_for_update()) <= 1
            ):
                raise ValidationError(
                    {
                        "detail": (
                            "At least one active administrator must remain."
                        )
                    }
                )

        user.is_active = activate
        user.save(update_fields=["is_active", "updated_at"])
        if not activate:
            revoke_refresh_tokens(user)
        return user
