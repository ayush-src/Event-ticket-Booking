from rest_framework.permissions import BasePermission


class HasAnyRole(BasePermission):
    allowed_roles = set()

    def has_permission(self, request, view):
        user = request.user
        role = getattr(user, "role", None)
        return bool(
            user
            and user.is_authenticated
            and role
            and role.name.upper() in self.allowed_roles
        )
