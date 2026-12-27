from common.permissions import HasAnyRole


class IsCustomer(HasAnyRole):
    message = "Customer access is required."
    allowed_roles = {"CUSTOMER"}
