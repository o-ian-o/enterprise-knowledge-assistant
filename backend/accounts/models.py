"""
Custom User model for the Enterprise Knowledge Assistant.

Extends Django's AbstractUser with role-based access control, department
tracking, and profile metadata. Uses email as the primary login identifier.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user model with email-based authentication and RBAC.

    Attributes:
        email: Unique email address used as the login identifier.
        role: Access level — admin, user (default), or viewer.
        department: Organisational department the user belongs to.
        avatar_url: Optional URL to the user's profile picture.
        created_at: Timestamp when the account was created.
        updated_at: Timestamp of the last profile update.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        USER = "user", "User"
        VIEWER = "viewer", "Viewer"

    email = models.EmailField(
        unique=True,
        db_index=True,
        help_text="Primary login identifier. Must be unique.",
    )
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.USER,
        db_index=True,
        help_text="Access level for the user.",
    )
    department = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="Organisational department.",
    )
    avatar_url = models.URLField(
        max_length=500,
        blank=True,
        default="",
        help_text="URL to the user's profile picture.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "accounts_user"
        ordering = ["-created_at"]
        verbose_name = "user"
        verbose_name_plural = "users"

    def __str__(self) -> str:
        return f"{self.email} ({self.get_role_display()})"

    @property
    def is_admin_user(self) -> bool:
        """Check whether the user has the admin role."""
        return self.role == self.Role.ADMIN

    @property
    def is_viewer(self) -> bool:
        """Check whether the user has the viewer (read-only) role."""
        return self.role == self.Role.VIEWER
