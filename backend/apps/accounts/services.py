import logging
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.accounts.tokens import email_verification_token

logger = logging.getLogger(__name__)

GENERIC_PASSWORD_RESET_MESSAGE = (
    "If an account exists for that email, a reset link has been sent."
)

GENERIC_EMAIL_VERIFICATION_MESSAGE = (
    "If an account exists for that email, a verification link has been sent."
)


def revoke_user_refresh_tokens(user):
    """Invalidate tracked refresh tokens after a password reset.

    SimpleJWT records issued refresh tokens in OutstandingToken when the
    blacklist app is installed. Blacklisting every tracked token prevents a
    session opened with the old password from refreshing after the reset.
    """

    for outstanding_token in OutstandingToken.objects.filter(user=user).iterator():
        BlacklistedToken.objects.get_or_create(token=outstanding_token)


def build_email_verification_url(user):
    """Build a frontend link whose verification token stays in the URL fragment."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    fragment = urlencode({"uid": uid, "token": token})
    return f"{settings.EMAIL_VERIFICATION_FRONTEND_URL}#{fragment}"


def send_email_verification_email(user):
    """Send a verification link, logging only that delivery failed."""
    verification_url = build_email_verification_url(user)
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60
    message = (
        "Confirm the email address for your CareerMate AI account.\n\n"
        f"{verification_url}\n\n"
        f"This link expires in {minutes} minutes.\n"
        "If you did not create an account, you can ignore this message.\n"
    )
    try:
        send_mail(
            subject="Verify your CareerMate AI email address",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        # Never log the address, token, or link; the API response stays generic.
        logger.warning("Email verification delivery failed.")


def build_password_reset_url(user):
    """Build a frontend link whose reset token is kept in the URL fragment."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    fragment = urlencode({"uid": uid, "token": token})
    return f"{settings.PASSWORD_RESET_FRONTEND_URL}#{fragment}"


def send_password_reset_email(user):
    """Deliver a reset link without revealing delivery success to the client."""
    reset_url = build_password_reset_url(user)
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60
    message = (
        "Use the link below to choose a new password for your CareerMate AI account.\n\n"
        f"{reset_url}\n\n"
        f"This link expires in {minutes} minutes and can be used once.\n"
        "If you did not request this change, you can ignore this message.\n"
    )
    try:
        send_mail(
            subject="Reset your CareerMate AI password",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        # Never log the address, token, or link; the API response stays generic.
        logger.warning("Password reset email delivery failed.")
