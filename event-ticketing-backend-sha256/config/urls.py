from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("common.urls")),
    path("api/v1/auth/", include("apps.users.urls")),
    path("api/v1/admin/", include("apps.users.admin_urls")),
    path("api/v1/", include("apps.venues.urls")),
    path("api/v1/", include("apps.events.urls")),
    path("api/v1/reservations/", include("apps.reservations.urls")),
    path("api/v1/bookings/", include("apps.bookings.urls")),
    path("api/v1/", include("apps.bookings.staff_urls")),
    path("api/v1/payments/", include("apps.payments.urls")),
    path("api/v1/", include("apps.cancellations.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/", include("apps.audit.report_urls")),
    path("api/v1/admin/", include("apps.audit.admin_urls")),
    path("api/v1/coupons/", include("apps.coupons.urls")),
    path("api/v1/", include("apps.coupons.organiser_urls")),
]
