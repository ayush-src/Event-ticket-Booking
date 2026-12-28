from common.permissions import HasAnyRole


class IsVenueManager(HasAnyRole):
    message = "Organiser or administrator access is required."
    allowed_roles = {"ORGANISER", "ADMIN", "ADMINISTRATOR"}
