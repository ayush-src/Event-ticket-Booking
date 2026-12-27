from common.permissions import HasAnyRole


class IsOrganiser(HasAnyRole):
    message = "Organiser access is required."
    allowed_roles = {"ORGANISER"}


class IsCustomer(HasAnyRole):
    message = "Customer access is required."
    allowed_roles = {"CUSTOMER"}
