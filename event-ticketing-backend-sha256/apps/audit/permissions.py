from common.permissions import HasAnyRole


class IsAdministrator(HasAnyRole):
    message = "Administrator access is required."
    allowed_roles = {"ADMIN", "ADMINISTRATOR"}


class IsOrganiserOrAdministrator(HasAnyRole):
    message = "Organiser or administrator access is required."
    allowed_roles = {"ORGANISER", "ADMIN", "ADMINISTRATOR"}
