from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user. The PRD only requires an Administrator role for now, but we
    model role explicitly so additional roles can be added without a migration
    that touches auth. Password hashing & session/JWT handling come from Django.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ADMIN)
    phone_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_administrator(self):
        return self.role == self.Role.ADMIN or self.is_superuser
