from collections.abc import Mapping

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import User
from apps.accounts.services import revoke_user_refresh_tokens
from apps.accounts.tokens import email_verification_token


def get_active_user_from_uid(uid):
    """Decode a URL-safe user id and return an active user, if any."""
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
    except (TypeError, ValueError, UnicodeDecodeError):
        return None
    if not user_id.isdigit():
        return None
    return User.objects.filter(pk=int(user_id), is_active=True).first()


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Normalize email before Simple JWT checks the password."""

    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()

        # Check verification only after the password is known to be correct.
        # This keeps account state private and avoids updating last_login,
        # which is part of the verification token's hash.
        if settings.REQUIRE_EMAIL_VERIFICATION:
            user = authenticate(
                request=self.context.get("request"),
                username=attrs[self.username_field],
                password=attrs["password"],
            )
            if user is not None and not user.email_verified:
                raise PermissionDenied(
                    "Verify your email address before signing in."
                )

        return super().validate(attrs)


class UserSerializer(serializers.ModelSerializer):
    """Expose only profile fields that are safe for the signed-in user."""

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "role", "email_verified", "created_at")
        read_only_fields = fields


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=120, trim_whitespace=True)
    role = serializers.ChoiceField(
        choices=(User.Role.STUDENT, User.Role.RECRUITER),
        default=User.Role.STUDENT,
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)

        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown field." for field in sorted(unknown_fields)}
            )
        return super().to_internal_value(data)

    def validate_email(self, value):
        normalized_email = value.strip().lower()
        if User.objects.filter(email__iexact=normalized_email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized_email

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "The passwords do not match."}
            )

        candidate = User(email=attrs["email"], full_name=attrs["full_name"])
        validate_password(attrs["password"], user=candidate)
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(write_only=True)

    def validate_refresh(self, value):
        from rest_framework_simplejwt.exceptions import TokenError
        from rest_framework_simplejwt.settings import api_settings
        from rest_framework_simplejwt.tokens import RefreshToken

        try:
            token = RefreshToken(value)
        except TokenError as error:
            raise serializers.ValidationError(
                "The refresh token is invalid, expired, or already revoked."
            ) from error

        token_user_id = token.get(api_settings.USER_ID_CLAIM)
        request_user_id = self.context["request"].user.pk
        if str(token_user_id) != str(request_user_id):
            raise serializers.ValidationError(
                "The refresh token does not belong to the signed-in user."
            )

        return token

    def save(self, **kwargs):
        self.validated_data["refresh"].blacklist()


class PasswordResetRequestSerializer(serializers.Serializer):
    """Accept only an email address for a non-enumerating reset request."""

    email = serializers.EmailField()

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)

        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown field." for field in sorted(unknown_fields)}
            )
        return super().to_internal_value(data)

    def validate_email(self, value):
        return value.strip().lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Validate a single-use reset link and the replacement password."""

    invalid_link_message = "This password reset link is invalid or has expired."

    uid = serializers.CharField(write_only=True)
    token = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)

        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown field." for field in sorted(unknown_fields)}
            )
        return super().to_internal_value(data)

    def get_user(self, uid):
        return get_active_user_from_uid(uid)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "The passwords do not match."}
            )

        user = self.get_user(attrs["uid"])
        if user is None or not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": self.invalid_link_message})

        validate_password(attrs["password"], user=user)
        attrs["user"] = user
        return attrs

    @transaction.atomic
    def save(self, **kwargs):
        user = self.validated_data["user"]
        user.set_password(self.validated_data["password"])
        user.save(update_fields=["password", "updated_at"])
        revoke_user_refresh_tokens(user)
        return user


class EmailVerificationRequestSerializer(serializers.Serializer):
    """Accept an email address for a non-enumerating verification request."""

    email = serializers.EmailField()

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)

        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown field." for field in sorted(unknown_fields)}
            )
        return super().to_internal_value(data)

    def validate_email(self, value):
        return value.strip().lower()


class EmailVerificationConfirmSerializer(serializers.Serializer):
    """Validate a verification link and mark the matching account verified."""

    invalid_link_message = "This verification link is invalid or has expired."

    uid = serializers.CharField(write_only=True)
    token = serializers.CharField(write_only=True)

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)

        unknown_fields = set(data) - set(self.fields)
        if unknown_fields:
            raise serializers.ValidationError(
                {field: "Unknown field." for field in sorted(unknown_fields)}
            )
        return super().to_internal_value(data)

    def validate(self, attrs):
        user = get_active_user_from_uid(attrs["uid"])
        if user is None or not email_verification_token.check_token(
            user, attrs["token"]
        ):
            raise serializers.ValidationError({"token": self.invalid_link_message})

        attrs["user"] = user
        return attrs

    def save(self, **kwargs):
        user = self.validated_data["user"]
        if not user.email_verified:
            user.email_verified = True
            user.email_verified_at = timezone.now()
            user.save(
                update_fields=(
                    "email_verified",
                    "email_verified_at",
                    "updated_at",
                )
            )
        return user
