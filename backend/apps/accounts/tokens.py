"""Tokens that are specific to email verification.

The salt keeps verification links separate from password-reset links, so one
kind of token cannot be reused for the other action.
"""

from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "apps.accounts.tokens.EmailVerificationTokenGenerator"


email_verification_token = EmailVerificationTokenGenerator()
