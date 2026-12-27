from apps.users.models import User


def admin_user_queryset():
    return User.objects.select_related("role").order_by("id")


def locked_user(user_id):
    return User.objects.select_for_update().select_related("role").get(pk=user_id)


def active_administrator_ids_for_update():
    return list(
        User.objects.select_for_update()
        .filter(
            is_active=True,
            role__name__in=["ADMIN", "ADMINISTRATOR"],
        )
        .values_list("pk", flat=True)
    )
