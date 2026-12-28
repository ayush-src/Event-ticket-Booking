from common.permissions import HasAnyRole


class IsCustomer(HasAnyRole):
    message = "Customer access is required."
    allowed_roles = {"CUSTOMER"}


class IsBookingStaff(HasAnyRole):
    message = "Booking staff access is required."
    allowed_roles = {"BOOKING_STAFF"}
