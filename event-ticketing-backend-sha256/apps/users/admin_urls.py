from django.urls import path

from apps.users.views import (
    AdminUserActivateView,
    AdminUserDetailView,
    AdminUserListCreateView,
    AdminUserSuspendView,
)

urlpatterns = [
    path("users/", AdminUserListCreateView.as_view(), name="admin-users"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path(
        "users/<int:pk>/suspend/",
        AdminUserSuspendView.as_view(),
        name="admin-user-suspend",
    ),
    path(
        "users/<int:pk>/activate/",
        AdminUserActivateView.as_view(),
        name="admin-user-activate",
    ),
]
