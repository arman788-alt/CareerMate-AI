from datetime import datetime, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.accounts.serializers import PasswordResetConfirmSerializer
from apps.accounts.services import GENERIC_PASSWORD_RESET_MESSAGE

UserModel = get_user_model()

REQUEST_URL = "/api/v1/auth/password-reset/"
CONFIRM_URL = "/api/v1/auth/password-reset/confirm/"
LOGIN_URL = "/api/v1/auth/login/"
OLD_PASSWORD = "CareerMate!Pass2026"
NEW_PASSWORD = "Zx7!qLm2#Vp9Kd4"
INVALID_LINK_MESSAGE = PasswordResetConfirmSerializer.invalid_link_message

THROTTLE_SETTINGS = {
    **settings.REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        "password_reset": "2/minute",
        "password_reset_confirm": "100/minute",
    },
}


def reset_payload(user, password=NEW_PASSWORD, **overrides):
    data = {
        "uid": urlsafe_base64_encode(force_bytes(user.pk)),
        "token": default_token_generator.make_token(user),
        "password": password,
        "password_confirm": password,
    }
    data.update(overrides)
    return data


@override_settings(
    PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",),
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class PasswordResetTests(APITestCase):
    def setUp(self):
        mail.outbox = []
        self.user = UserModel.objects.create_user(
            email="student@example.com",
            password=OLD_PASSWORD,
            full_name="Alex Student",
            role=User.Role.STUDENT,
        )

    def request_reset(self, email=None):
        return self.client.post(
            REQUEST_URL,
            {"email": email or self.user.email},
            format="json",
        )

    def confirm_reset(self, payload):
        return self.client.post(CONFIRM_URL, payload, format="json")

    def reset_params_from_email(self, index=0):
        link = next(
            line.strip()
            for line in mail.outbox[index].body.splitlines()
            if "reset-password#" in line
        )
        fragment = parse_qs(urlparse(link).fragment)
        return fragment["uid"][0], fragment["token"][0]

    def test_known_and_unknown_emails_get_the_same_generic_response(self):
        known = self.request_reset()
        unknown = self.request_reset("nobody@example.com")

        self.assertEqual(known.status_code, status.HTTP_200_OK)
        self.assertEqual(unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(known.data, unknown.data)
        self.assertEqual(known.data, {"detail": GENERIC_PASSWORD_RESET_MESSAGE})
        self.assertNotIn("email", str(known.data).lower())
        self.assertNotIn("token", str(known.data).lower())
        self.assertEqual(len(mail.outbox), 1)

    def test_uppercase_email_is_normalized_and_link_uses_a_url_fragment(self):
        response = self.request_reset("STUDENT@EXAMPLE.COM")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        link = next(
            line.strip()
            for line in mail.outbox[0].body.splitlines()
            if "reset-password#" in line
        )
        parsed = urlparse(link)
        fragment = parse_qs(parsed.fragment)
        self.assertTrue(parsed.path.endswith("/reset-password"))
        self.assertEqual(parsed.query, "")
        self.assertEqual(set(fragment), {"uid", "token"})
        self.assertTrue(fragment["token"][0])

    def test_complete_workflow_changes_password_without_exposing_user_data(self):
        request_response = self.request_reset()
        uid, token = self.reset_params_from_email()
        confirm_response = self.confirm_reset(
            {
                "uid": uid,
                "token": token,
                "password": NEW_PASSWORD,
                "password_confirm": NEW_PASSWORD,
            }
        )

        self.assertEqual(request_response.status_code, status.HTTP_200_OK)
        self.assertEqual(confirm_response.status_code, status.HTTP_200_OK)
        self.assertNotIn("email", str(confirm_response.data).lower())
        self.assertNotIn("token", str(confirm_response.data).lower())

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertFalse(self.user.check_password(OLD_PASSWORD))
        self.assertEqual(
            self.client.post(
                LOGIN_URL, {"email": self.user.email, "password": OLD_PASSWORD}, format="json"
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                LOGIN_URL, {"email": self.user.email, "password": NEW_PASSWORD}, format="json"
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_password_reset_revokes_existing_refresh_tokens(self):
        login_response = self.client.post(
            LOGIN_URL,
            {"email": self.user.email, "password": OLD_PASSWORD},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        refresh = login_response.data["refresh"]

        self.request_reset()
        uid, token = self.reset_params_from_email()
        confirm_response = self.confirm_reset(
            {
                "uid": uid,
                "token": token,
                "password": NEW_PASSWORD,
                "password_confirm": NEW_PASSWORD,
            }
        )

        self.assertEqual(confirm_response.status_code, status.HTTP_200_OK)
        refreshed = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refreshed.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_token_is_rejected_without_changing_password(self):
        response = self.confirm_reset(reset_payload(self.user, token="not-a-real-token"))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["token"][0], INVALID_LINK_MESSAGE)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(OLD_PASSWORD))

    def test_expired_token_is_rejected(self):
        payload = reset_payload(self.user)
        expired_now = datetime.now() + timedelta(
            seconds=settings.PASSWORD_RESET_TIMEOUT + 60
        )

        with patch.object(default_token_generator, "_now", return_value=expired_now):
            response = self.confirm_reset(payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["token"][0], INVALID_LINK_MESSAGE)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(OLD_PASSWORD))

    def test_token_cannot_be_reused_after_a_successful_reset(self):
        self.request_reset()
        uid, token = self.reset_params_from_email()
        payload = {
            "uid": uid,
            "token": token,
            "password": NEW_PASSWORD,
            "password_confirm": NEW_PASSWORD,
        }

        first = self.confirm_reset(payload)
        second = self.confirm_reset(payload)

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(second.data["token"][0], INVALID_LINK_MESSAGE)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

    def test_token_issued_for_another_user_cannot_reset_this_user(self):
        other_user = UserModel.objects.create_user(
            email="other@example.com",
            password=OLD_PASSWORD,
            full_name="Other Student",
            role=User.Role.STUDENT,
        )
        payload = reset_payload(
            self.user,
            uid=urlsafe_base64_encode(force_bytes(other_user.pk)),
        )

        response = self.confirm_reset(payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["token"][0], INVALID_LINK_MESSAGE)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(OLD_PASSWORD))

    def test_weak_password_and_mismatched_confirmation_are_rejected(self):
        weak = self.confirm_reset(reset_payload(self.user, password="12345678"))
        mismatch = self.confirm_reset(
            reset_payload(self.user, password_confirm="Different!Pass2026")
        )

        self.assertEqual(weak.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", weak.data)
        self.assertEqual(mismatch.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", mismatch.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(OLD_PASSWORD))

    def test_inactive_account_does_not_send_a_link_or_reveal_its_state(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.request_reset()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"detail": GENERIC_PASSWORD_RESET_MESSAGE})
        self.assertEqual(len(mail.outbox), 0)


@override_settings(
    REST_FRAMEWORK=THROTTLE_SETTINGS,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class PasswordResetThrottleTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_request_endpoint_is_rate_limited(self):
        first = self.client.post(REQUEST_URL, {"email": "student@example.com"}, format="json")
        second = self.client.post(REQUEST_URL, {"email": "student@example.com"}, format="json")
        third = self.client.post(REQUEST_URL, {"email": "student@example.com"}, format="json")

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(third.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
