from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.administration.models import AuditEvent


class AdminAuditEventAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin@example.com", "StrongPassword123!", full_name="Platform Admin"
        )
        self.student = User.objects.create_user(
            "student@example.com", "StrongPassword123!", full_name="Student",
            role=User.Role.STUDENT,
        )
        AuditEvent.objects.create(
            actor=self.admin,
            action="user_updated",
            entity_type="user",
            entity_id="42",
            metadata={
                "changes": {"role": {"from": "student", "to": "recruiter"}},
                "resume_text": "private resume data must not appear",
            },
        )
        AuditEvent.objects.create(
            actor=self.admin,
            action="company_status_updated",
            entity_type="company",
            entity_id="7",
            metadata={"is_active": {"from": True, "to": False}},
        )

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def test_admin_can_filter_paginated_audit_events_with_safe_metadata(self):
        self.authenticate(self.admin)
        response = self.client.get(
            "/api/v1/admin/audit-events/?entity_type=user&search=Platform"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        row = response.data["results"][0]
        self.assertEqual(row["actor_name"], "Platform Admin")
        self.assertEqual(row["metadata"], {
            "changes": {"role": {"from": "student", "to": "recruiter"}}
        })
        self.assertNotIn("email", row)
        self.assertNotIn("resume_text", str(row))
        self.assertNotIn("private resume", str(row))

    def test_only_administrators_can_read_audit_events(self):
        anonymous = self.client.get("/api/v1/admin/audit-events/")
        self.authenticate(self.student)
        student_response = self.client.get("/api/v1/admin/audit-events/")

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(student_response.status_code, 403)
