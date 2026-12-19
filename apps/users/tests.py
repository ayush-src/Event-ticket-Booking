from django.test import SimpleTestCase
from django.urls import resolve, reverse

from apps.users.views import (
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
        ]

        for name, expected_path, expected_view in cases:
            path = reverse(name)
            self.assertEqual(path, expected_path)
            match = resolve(path)
            if expected_view is not None:
                self.assertTrue(match.func.view_class is expected_view)
