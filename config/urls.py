from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("common.urls")),
    path("api/v1/auth/", include("apps.users.urls")),
]
