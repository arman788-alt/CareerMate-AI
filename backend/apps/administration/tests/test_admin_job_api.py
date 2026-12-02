from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.administration.models import AuditEvent
from apps.companies.models import Company
from apps.jobs.models import Job


class AdminJobAPITests(APITestCase):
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
        company = Company.objects.create(name="Northwind Systems")
        self.published_job = Job.objects.create(
            company=company,
            created_by=self.recruiter,
            title="Junior Python Developer",
            description="Build backend services.",
            employment_type=Job.EmploymentType.FULL_TIME,
            status=Job.Status.PUBLISHED,
            published_at=timezone.now(),
            application_deadline=timezone.localdate() + timedelta(days=30),
        )
        self.draft_job = Job.objects.create(
            company=company,
            created_by=self.recruiter,
            title="Data Analyst Intern",
            description="Analyze product data.",
            employment_type=Job.EmploymentType.INTERNSHIP,
            status=Job.Status.DRAFT,
        )

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def test_admin_can_search_and_filter_jobs(self):
        self.authenticate(self.admin)
        response = self.client.get("/api/v1/admin/jobs/?search=Northwind&status=published")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        row = response.data["results"][0]
        self.assertEqual(row["id"], self.published_job.pk)
        self.assertEqual(row["company_name"], "Northwind Systems")
        self.assertNotIn("description", row)
        self.assertNotIn("created_by", row)

    def test_admin_can_close_and_archive_with_audit_record(self):
        self.authenticate(self.admin)
        close_response = self.client.patch(
            f"/api/v1/admin/jobs/{self.published_job.pk}/status/",
            {"status": Job.Status.CLOSED}, format="json",
        )
        archive_response = self.client.patch(
            f"/api/v1/admin/jobs/{self.published_job.pk}/status/",
            {"status": Job.Status.ARCHIVED}, format="json",
        )

        self.assertEqual(close_response.status_code, 200)
        self.assertEqual(archive_response.status_code, 200)
        events = AuditEvent.objects.filter(
            entity_type="job", entity_id=str(self.published_job.pk)
        ).order_by("pk")
        self.assertEqual(events.count(), 2)
        self.assertEqual(events.first().metadata["status"], {"from": "published", "to": "closed"})
        self.assertEqual(events.last().metadata["status"], {"from": "closed", "to": "archived"})

    def test_admin_can_archive_draft_and_restore_archived_job_as_draft(self):
        self.authenticate(self.admin)
        archive = self.client.patch(
            f"/api/v1/admin/jobs/{self.draft_job.pk}/status/",
            {"status": Job.Status.ARCHIVED}, format="json",
        )
        restore = self.client.patch(
            f"/api/v1/admin/jobs/{self.draft_job.pk}/status/",
            {"status": Job.Status.DRAFT}, format="json",
        )

        self.assertEqual(archive.status_code, 200)
        self.assertEqual(restore.status_code, 200)
        self.assertEqual(restore.data["status"], Job.Status.DRAFT)

    def test_admin_cannot_publish_or_change_job_content_through_moderation_api(self):
        self.authenticate(self.admin)
        publish = self.client.patch(
            f"/api/v1/admin/jobs/{self.draft_job.pk}/status/",
            {"status": Job.Status.PUBLISHED}, format="json",
        )
        edit_content = self.client.patch(
            f"/api/v1/admin/jobs/{self.draft_job.pk}/status/",
            {"title": "Changed title"}, format="json",
        )

        self.assertEqual(publish.status_code, 400)
        self.assertEqual(edit_content.status_code, 400)
        self.draft_job.refresh_from_db()
        self.assertEqual(self.draft_job.status, Job.Status.DRAFT)
        self.assertEqual(self.draft_job.title, "Data Analyst Intern")

    def test_only_administrators_can_review_or_moderate_jobs(self):
        anonymous = self.client.get("/api/v1/admin/jobs/")
        self.authenticate(self.student)
        student = self.client.get("/api/v1/admin/jobs/")
        self.authenticate(self.recruiter)
        recruiter = self.client.patch(
            f"/api/v1/admin/jobs/{self.published_job.pk}/status/",
            {"status": Job.Status.CLOSED}, format="json",
        )

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(student.status_code, 403)
        self.assertEqual(recruiter.status_code, 403)
