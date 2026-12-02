from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.administration.models import AuditEvent
from apps.companies.models import Company, CompanyMembership


class AdminCompanyAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            "admin@example.com", "StrongPassword123!", full_name="Platform Admin"
        )
        self.student = User.objects.create_user(
            "student@example.com", "StrongPassword123!", full_name="Student",
            role=User.Role.STUDENT,
        )
        self.recruiter = User.objects.create_user(
            "recruiter@example.com", "StrongPassword123!", full_name="Recruiter",
            role=User.Role.RECRUITER,
        )
        self.company = Company.objects.create(
            name="Northwind Systems", description="Company profile", location="Dhaka"
        )
        CompanyMembership.objects.create(
            company=self.company, user=self.recruiter, role=CompanyMembership.Role.OWNER
        )

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def test_admin_can_search_filter_companies_and_review_safe_fields(self):
        self.authenticate(self.admin)
        response = self.client.get("/api/v1/admin/companies/?search=Northwind&is_active=true")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        result = response.data["results"][0]
        self.assertEqual(result["id"], self.company.pk)
        self.assertEqual(result["recruiter_count"], 1)
        self.assertNotIn("memberships", result)

    def test_admin_can_suspend_and_reactivate_company_with_audit(self):
        self.authenticate(self.admin)
        suspend = self.client.patch(
            f"/api/v1/admin/companies/{self.company.pk}/status/",
            {"is_active": False}, format="json",
        )
        reactivate = self.client.patch(
            f"/api/v1/admin/companies/{self.company.pk}/status/",
            {"is_active": True}, format="json",
        )

        self.assertEqual(suspend.status_code, 200)
        self.assertFalse(suspend.data["is_active"])
        self.assertEqual(reactivate.status_code, 200)
        events = AuditEvent.objects.filter(entity_type="company", entity_id=str(self.company.pk)).order_by("pk")
        self.assertEqual(events.count(), 2)
        self.assertEqual(events.last().actor, self.admin)
        self.assertEqual(events.first().metadata["is_active"], {"from": True, "to": False})
        self.assertEqual(events.last().metadata["is_active"], {"from": False, "to": True})

    def test_company_status_endpoint_rejects_other_fields_and_empty_patch(self):
        self.authenticate(self.admin)
        unsafe = self.client.patch(
            f"/api/v1/admin/companies/{self.company.pk}/status/",
            {"name": "Changed"}, format="json",
        )
        empty = self.client.patch(
            f"/api/v1/admin/companies/{self.company.pk}/status/", {}, format="json"
        )

        self.assertEqual(unsafe.status_code, 400)
        self.assertEqual(empty.status_code, 400)
        self.company.refresh_from_db()
        self.assertEqual(self.company.name, "Northwind Systems")
        self.assertFalse(AuditEvent.objects.filter(entity_type="company").exists())

    def test_company_admin_endpoints_require_administrator(self):
        anonymous = self.client.get("/api/v1/admin/companies/")
        self.authenticate(self.student)
        student = self.client.get("/api/v1/admin/companies/")
        self.authenticate(self.recruiter)
        recruiter = self.client.patch(
            f"/api/v1/admin/companies/{self.company.pk}/status/",
            {"is_active": False}, format="json",
        )

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(student.status_code, 403)
        self.assertEqual(recruiter.status_code, 403)
