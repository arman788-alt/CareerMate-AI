from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.accounts.permissions import IsAdministrator, IsRecruiter, IsStudent

UserModel = get_user_model()


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class RegistrationTests(APITestCase):
    url = "/api/v1/auth/register/"

    def registration_data(self, **overrides):
        data = {
            "email": "student@example.com",
            "full_name": "Alex Student",
            "role": User.Role.STUDENT,
            "password": "CareerMate!Pass2026",
            "password_confirm": "CareerMate!Pass2026",
        }
        data.update(overrides)
        return data

    def test_student_registration_returns_tokens_and_safe_user(self):
        response = self.client.post(self.url, self.registration_data(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.STUDENT)
        self.assertNotIn("password", response.data["user"])
        self.assertNotIn("is_superuser", response.data["user"])

        user = UserModel.objects.get(email="student@example.com")
        self.assertTrue(user.check_password("CareerMate!Pass2026"))
        self.assertNotEqual(user.password, "CareerMate!Pass2026")

    def test_recruiter_can_register(self):
        response = self.client.post(
            self.url,
            self.registration_data(
                email="recruiter@example.com",
                full_name="Riley Recruiter",
                role=User.Role.RECRUITER,
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["role"], User.Role.RECRUITER)

    def test_administrator_role_cannot_be_self_assigned(self):
        response = self.client.post(
            self.url,
            self.registration_data(role=User.Role.ADMINISTRATOR),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(UserModel.objects.exists())

    def test_privileged_fields_are_rejected(self):
        response = self.client.post(
            self.url,
            self.registration_data(is_staff=True, is_superuser=True),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(UserModel.objects.exists())

    def test_invalid_email_and_weak_password_are_rejected(self):
        invalid_email = self.client.post(
            self.url,
            self.registration_data(email="not-an-email"),
            format="json",
        )
        weak_password = self.client.post(
            self.url,
            self.registration_data(
                password="123",
                password_confirm="123",
            ),
            format="json",
        )

        self.assertEqual(invalid_email.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(weak_password.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(UserModel.objects.exists())

    def test_password_confirmation_and_duplicate_email_are_rejected(self):
        mismatch = self.client.post(
            self.url,
            self.registration_data(password_confirm="Different!Pass2026"),
            format="json",
        )
        self.client.post(self.url, self.registration_data(), format="json")
        duplicate = self.client.post(
            self.url,
            self.registration_data(email="STUDENT@example.com"),
            format="json",
        )

        self.assertEqual(mismatch.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(UserModel.objects.count(), 1)


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class LoginAndTokenTests(APITestCase):
    login_url = "/api/v1/auth/login/"
    refresh_url = "/api/v1/auth/token/refresh/"

    def setUp(self):
        self.user = UserModel.objects.create_user(
            email="person@example.com",
            full_name="Pat Person",
            password="CareerMate!Pass2026",
        )

    def test_login_returns_access_and_refresh_tokens(self):
        response = self.client.post(
            self.login_url,
            {"email": "PERSON@EXAMPLE.COM", "password": "CareerMate!Pass2026"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            self.login_url,
            {"email": "person@example.com", "password": "incorrect"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unknown_email_is_rejected(self):
        response = self.client.post(
            self.login_url,
            {"email": "missing@example.com", "password": "CareerMate!Pass2026"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_returns_a_new_access_token(self):
        login = self.client.post(
            self.login_url,
            {"email": "person@example.com", "password": "CareerMate!Pass2026"},
            format="json",
        )
        response = self.client.post(
            self.refresh_url,
            {"refresh": login.data["refresh"]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class CurrentUserAndLogoutTests(APITestCase):
    me_url = "/api/v1/auth/me/"
    logout_url = "/api/v1/auth/logout/"

    def setUp(self):
        self.user = UserModel.objects.create_user(
            email="person@example.com",
            full_name="Pat Person",
            password="CareerMate!Pass2026",
        )
        self.login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "person@example.com", "password": "CareerMate!Pass2026"},
            format="json",
        ).data

    def test_profile_requires_authentication(self):
        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_returns_only_safe_account_fields(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.login['access']}")
        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertEqual(response.data["role"], User.Role.STUDENT)
        self.assertNotIn("password", response.data)
        self.assertNotIn("is_staff", response.data)
        self.assertNotIn("is_superuser", response.data)

    def test_logout_blacklists_refresh_token(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.login['access']}")
        logout = self.client.post(
            self.logout_url,
            {"refresh": self.login["refresh"]},
            format="json",
        )
        refresh = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": self.login["refresh"]},
            format="json",
        )

        self.assertEqual(logout.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(refresh.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_rejects_another_users_refresh_token(self):
        other_user = UserModel.objects.create_user(
            email="other@example.com",
            full_name="Other Person",
            password="CareerMate!Pass2026",
        )
        from rest_framework_simplejwt.tokens import RefreshToken

        other_refresh = str(RefreshToken.for_user(other_user))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.login['access']}")
        response = self.client.post(
            self.logout_url,
            {"refresh": other_refresh},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class RolePermissionTests(SimpleTestCase):
    def test_role_permissions_allow_only_the_matching_role(self):
        for role, permission_class in (
            (User.Role.STUDENT, IsStudent),
            (User.Role.RECRUITER, IsRecruiter),
            (User.Role.ADMINISTRATOR, IsAdministrator),
        ):
            user = type(
                "User",
                (),
                {"is_authenticated": True, "role": role},
            )()
            request = type("Request", (), {"user": user})()

            self.assertTrue(permission_class().has_permission(request, None))
            for other_role, other_permission in (
                (User.Role.STUDENT, IsStudent),
                (User.Role.RECRUITER, IsRecruiter),
                (User.Role.ADMINISTRATOR, IsAdministrator),
            ):
                if other_role != role:
                    self.assertFalse(other_permission().has_permission(request, None))
