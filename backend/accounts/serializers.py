"""
Serializers for the accounts app.

Provides serializers for user registration, login response shaping,
profile read/update, and general user representation.
"""

from __future__ import annotations

import logging
from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

logger = logging.getLogger(__name__)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for public user representation.

    Used when embedding user data inside other API responses (e.g. document
    ownership, chat history).
    """

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "role",
            "department",
            "avatar_url",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer for new user registration.

    Validates that the two password fields match and that the password
    passes Django's built-in password validators.
    """

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={"input_type": "password"},
        help_text="Must be at least 8 characters.",
    )
    password_confirm = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        help_text="Must match the password field.",
    )

    class Meta:
        model = User
        fields = [
            "email",
            "username",
            "password",
            "password_confirm",
            "first_name",
            "last_name",
            "department",
        ]

    def validate_email(self, value: str) -> str:
        """Normalise and ensure the email is unique."""
        normalised = value.lower().strip()
        if User.objects.filter(email=normalised).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalised

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Ensure passwords match and pass Django validators."""
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data: dict[str, Any]) -> User:
        """Create a new user with a properly hashed password."""
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        logger.info("New user registered: %s", user.email)
        return user


class LoginSerializer(serializers.Serializer):
    """
    Serializer for the login request payload.

    Not tied to a model — simply validates credentials are provided.
    Actual authentication is handled by the view / Simple JWT.
    """

    email = serializers.EmailField(help_text="Registered email address.")
    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for viewing and updating the current user's profile.

    The email and role fields are read-only to prevent self-escalation.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "role",
            "department",
            "avatar_url",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "email", "role", "created_at", "updated_at"]

    def validate_username(self, value: str) -> str:
        """Ensure the new username is not taken by another user."""
        request = self.context.get("request")
        if (
            request
            and User.objects.filter(username=value)
            .exclude(pk=request.user.pk)
            .exists()
        ):
            raise serializers.ValidationError("This username is already taken.")
        return value
