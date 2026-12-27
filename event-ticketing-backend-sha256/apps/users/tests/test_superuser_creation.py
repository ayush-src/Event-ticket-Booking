from unittest.mock import patch

from django.test import SimpleTestCase

from apps.users.models import Role, User, UserManager


class SuperuserCreationTests(SimpleTestCase):
    def test_create_superuser_uses_configured_admin_role(self):
        admin_role = Role(id=1, name="ADMIN")
        with (
            patch("apps.users.models.Role.objects.filter") as role_filter,
            patch.object(UserManager, "create_user", return_value=object()) as create_user,
        ):
            role_filter.return_value.first.return_value = admin_role

            user = User.objects.create_superuser(
                email="admin@example.com",
                password="safe-test-password",
                username="admin",
                first_name="Admin",
            )

        self.assertIs(user, create_user.return_value)
        role_filter.assert_called_once()
        create_user.assert_called_once_with(
            email="admin@example.com",
            password="safe-test-password",
            role=admin_role,
            username="admin",
            first_name="Admin",
            is_active=True,
        )
