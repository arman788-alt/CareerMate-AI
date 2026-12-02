from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.tokens import email_verification_token


@override_settings(
    PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",),
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    REQUIRE_EMAIL_VERIFICATION=False,
)
class EmailVerificationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def create_user(self, email="student@example.com", **extra_fields):
        return User.objects.create_user(
            email=email,
            full_name="Student User",
            password="CareerMate!Pass2026",
            role=User.Role.STUDENT,
            **extra_fields,
        )

    def verification_payload(self, user, token=None):
        return {
            "uid": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": token or email_verification_token.make_token(user),
        }

    def test_registration_does_not_require_verification_by_default(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "new@example.com",
                "full_name": "New Student",
                "role": "student",
                "password": "CareerMate!Pass2026",
                "password_confirm": "CareerMate!Pass2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertFalse(response.data["user"]["email_verified"])
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(REQUIRE_EMAIL_VERIFICATION=True)
    def test_registration_sends_a_link_and_defers_tokens_when_required(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "new@example.com",
                "full_name": "New Student",
                "role": "student",
                "password": "CareerMate!Pass2026",
                "password_confirm": "CareerMate!Pass2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["verification_required"])
        self.assertNotIn("access", response.data)
        user = User.objects.get(email="new@example.com")
        self.assertFalse(user.email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/verify-email#", mail.outbox[0].body)

    def test_confirming_a_valid_link_marks_the_account_verified(self):
        user = self.create_user()
        payload = self.verification_payload(user)

        response = self.client.post(
            "/api/v1/auth/email-verification/confirm/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
        self.assertIsNotNone(user.email_verified_at)

    def test_confirming_an_invalid_token_is_rejected(self):
        user = self.create_user()

        response = self.client.post(
            "/api/v1/auth/email-verification/confirm/",
            self.verification_payload(user, token="not-a-real-token"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        user.refresh_from_db()
        self.assertFalse(user.email_verified)

    def test_request_is_generic_for_an_unknown_email(self):
        response = self.client.post(
            "/api/v1/auth/email-verification/",
            {"email": "missing@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("If an account exists", response.data["detail"])
        self.assertEqual(len(mail.outbox), 0)

    def test_request_sends_only_for_an_unverified_account(self):
        unverified = self.create_user(email="unverified@example.com")
        self.create_user(email="verified@example.com", email_verified=True)

        unverified_response = self.client.post(
            "/api/v1/auth/email-verification/",
            {"email": unverified.email},
            format="json",
        )
        verified_response = self.client.post(
            "/api/v1/auth/email-verification/",
            {"email": "verified@example.com"},
            format="json",
        )

        self.assertEqual(unverified_response.status_code, status.HTTP_200_OK)
        self.assertEqual(verified_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [unverified.email])

    @override_settings(REQUIRE_EMAIL_VERIFICATION=True)
    def test_login_is_blocked_until_the_email_is_verified(self):
        self.create_user(email="blocked@example.com")
        credentials = {
            "email": "blocked@example.com",
            "password": "CareerMate!Pass2026",
        }

        blocked_response = self.client.post(
            "/api/v1/auth/login/",
            credentials,
            format="json",
        )

        user = User.objects.get(email="blocked@example.com")
        user.email_verified = True
        user.save(update_fields=("email_verified",))
        allowed_response = self.client.post(
            "/api/v1/auth/login/",
            credentials,
            format="json",
        )

        self.assertEqual(blocked_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("Verify your email", blocked_response.data["detail"])
        self.assertEqual(allowed_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", allowed_response.data)

    @override_settings(REQUIRE_EMAIL_VERIFICATION=True)
    def test_blocked_login_does_not_invalidate_the_verification_link(self):
        user = self.create_user(email="waiting@example.com")
        payload = self.verification_payload(user)

        blocked_response = self.client.post(
            "/api/v1/auth/login/",
            {
                "email": "waiting@example.com",
                "password": "CareerMate!Pass2026",
            },
            format="json",
        )
        confirm_response = self.client.post(
            "/api/v1/auth/email-verification/confirm/",
            payload,
            format="json",
        )

        self.assertEqual(blocked_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(confirm_response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
