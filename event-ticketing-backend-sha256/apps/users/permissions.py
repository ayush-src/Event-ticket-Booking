from common.permissions import HasAnyRole


class IsAdministrator(HasAnyRole):
    message = "Administrator access is required."
    allowed_roles = {"ADMIN", "ADMINISTRATOR"}
