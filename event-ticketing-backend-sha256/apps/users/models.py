from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class Role(models.Model):
    name = models.CharField(max_length=30, unique=True)
    description = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "roles"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        role = extra_fields.pop("role", None)
        if role is None:
            role = Role.objects.filter(
                models.Q(name__iexact="ADMIN")
                | models.Q(name__iexact="ADMINISTRATOR")
            ).first()
        if role is None:
            raise ValueError("An ADMIN or ADMINISTRATOR role is required.")

        extra_fields.setdefault("is_active", True)
        return self.create_user(
            email=email,
            password=password,
            role=role,
            **extra_fields,
        )


class User(AbstractBaseUser):
    role = models.ForeignKey(
        Role, on_delete=models.PROTECT, db_column="role_id", related_name="users"
    )
    username = models.CharField(max_length=150, unique=True)
    email = models.CharField(max_length=254, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name"]

    objects = UserManager()

    class Meta:
        managed = False
        db_table = "users"

    def __str__(self):
        return self.email
