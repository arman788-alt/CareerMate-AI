from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.administration.models import AuditEvent


class AdminUserAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin@example.com",
            "StrongPassword123!",
            full_name="Platform Admin",
        )
        self.student = User.objects.create_user(
            "student@example.com",
            "StrongPassword123!",
            full_name="Student Person",
            role=User.Role.STUDENT,
        )
        self.recruiter = User.objects.create_user(
            "recruiter@example.com",
            "StrongPassword123!",
            full_name="Recruiter Person",
            role=User.Role.RECRUITER,
        )

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def test_admin_can_search_and_filter_users_without_sensitive_fields(self):
        self.authenticate(self.admin)

        response = self.client.get("/api/v1/admin/users/?search=Student&role=student&is_active=true")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        row = response.data["results"][0]
        self.assertEqual(row["id"], self.student.pk)
        self.assertEqual(row["email"], self.student.email)
        self.assertNotIn("password", row)
        self.assertNotIn("is_superuser", row)
        self.assertNotIn("last_login", row)

    def test_admin_can_change_candidate_role_and_active_state_with_audit_record(self):
        self.authenticate(self.admin)

        response = self.client.patch(
            f"/api/v1/admin/users/{self.student.pk}/",
            {"role": User.Role.RECRUITER, "is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.role, User.Role.RECRUITER)
        self.assertFalse(self.student.is_active)
        event = AuditEvent.objects.get(entity_type="user", entity_id=str(self.student.pk))
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.action, "user_updated")
        self.assertEqual(event.metadata["changes"]["role"], {"from": "student", "to": "recruiter"})
        self.assertNotIn("email", str(event.metadata))

    def test_api_cannot_grant_admin_or_change_privileged_flags(self):
        self.authenticate(self.admin)

        role_response = self.client.patch(
            f"/api/v1/admin/users/{self.student.pk}/",
            {"role": User.Role.ADMINISTRATOR},
            format="json",
        )
        flags_response = self.client.patch(
            f"/api/v1/admin/users/{self.student.pk}/",
            {"is_superuser": True},
            format="json",
        )

        self.assertEqual(role_response.status_code, 400)
        self.assertEqual(flags_response.status_code, 400)
        self.student.refresh_from_db()
        self.assertEqual(self.student.role, User.Role.STUDENT)
        self.assertFalse(self.student.is_superuser)

    def test_admin_api_cannot_modify_administrator_accounts(self):
        other_admin = User.objects.create_superuser(
            "other-admin@example.com",
            "StrongPassword123!",
            full_name="Other Admin",
        )
        self.authenticate(self.admin)

        response = self.client.patch(
            f"/api/v1/admin/users/{other_admin.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        other_admin.refresh_from_db()
        self.assertTrue(other_admin.is_active)

    def test_only_administrators_can_access_admin_user_endpoints(self):
        anonymous_response = self.client.get("/api/v1/admin/users/")
        self.authenticate(self.student)
        student_response = self.client.get("/api/v1/admin/users/")
        self.authenticate(self.recruiter)
        recruiter_response = self.client.patch(
            f"/api/v1/admin/users/{self.student.pk}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(anonymous_response.status_code, 401)
        self.assertEqual(student_response.status_code, 403)
        self.assertEqual(recruiter_response.status_code, 403)

    def test_empty_patch_is_rejected_and_does_not_create_audit_event(self):
        self.authenticate(self.admin)

        response = self.client.patch(
            f"/api/v1/admin/users/{self.student.pk}/", {}, format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(AuditEvent.objects.exists())
