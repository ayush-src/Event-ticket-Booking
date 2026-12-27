from types import SimpleNamespace

from django.test import SimpleTestCase
from django.urls import resolve, reverse

from apps.users.permissions import IsAdministrator
from apps.users.views import (
    AdminUserActivateView,
    AdminUserDetailView,
    AdminUserListCreateView,
    AdminUserSuspendView,
    ChangePasswordView,
    DeactivateAccountView,
    LoginView,
    LogoutView,
    MeView,
    RegisterView,
)


class AuthUrlTests(SimpleTestCase):
    def test_auth_endpoints_resolve_to_auth_views(self):
        cases = [
            ("auth-register", "/api/v1/auth/register/", RegisterView),
            ("auth-login", "/api/v1/auth/login/", LoginView),
            ("auth-refresh", "/api/v1/auth/refresh/", None),
            ("auth-verify", "/api/v1/auth/verify/", None),
            ("auth-logout", "/api/v1/auth/logout/", LogoutView),
            ("auth-password-change", "/api/v1/auth/password/change/", ChangePasswordView),
            ("auth-deactivate", "/api/v1/auth/deactivate/", DeactivateAccountView),
            ("auth-me", "/api/v1/auth/me/", MeView),
            ("admin-users", "/api/v1/admin/users/", AdminUserListCreateView),
            ("admin-user-detail", "/api/v1/admin/users/42/", AdminUserDetailView),
            ("admin-user-suspend", "/api/v1/admin/users/42/suspend/", AdminUserSuspendView),
            ("admin-user-activate", "/api/v1/admin/users/42/activate/", AdminUserActivateView),
        ]

        for name, expected_path, expected_view in cases:
            kwargs = {"pk": 42} if name in {
                "admin-user-detail",
                "admin-user-suspend",
                "admin-user-activate",
            } else None
            path = reverse(name, kwargs=kwargs)
            self.assertEqual(path, expected_path)
            match = resolve(path)
            if expected_view is not None:
                self.assertTrue(match.func.view_class is expected_view)


class IsAdministratorTests(SimpleTestCase):
    def test_only_administrator_roles_are_allowed(self):
        permission = IsAdministrator()
        for role_name, expected in (
            ("ADMIN", True),
            ("administrator", True),
            ("ORGANISER", False),
            ("BOOKING_STAFF", False),
            ("CUSTOMER", False),
        ):
            request = SimpleNamespace(
                user=SimpleNamespace(
                    is_authenticated=True,
                    role=SimpleNamespace(name=role_name),
                )
            )
            self.assertEqual(permission.has_permission(request, None), expected)

    def test_anonymous_user_is_denied(self):
        request = SimpleNamespace(
            user=SimpleNamespace(is_authenticated=False)
        )
        self.assertFalse(IsAdministrator().has_permission(request, None))
