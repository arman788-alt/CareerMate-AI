from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.administration.models import AuditEvent
from apps.applications.models import JobApplication
from apps.companies.models import Company
from apps.jobs.models import Job
from apps.profiles.models import Department, StudentProfile, University


class AdminAnalyticsAPITests(APITestCase):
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
        company = Company.objects.create(name="Analytics Company")
        self.published_job = Job.objects.create(
            company=company,
            created_by=self.recruiter,
            title="Backend Developer",
            description="Build APIs.",
            employment_type=Job.EmploymentType.FULL_TIME,
            status=Job.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Job.objects.create(
            company=company,
            created_by=self.recruiter,
            title="Data Intern",
            description="Analyze data.",
            employment_type=Job.EmploymentType.INTERNSHIP,
        )
        university = University.objects.create(name="Example University")
        department = Department.objects.create(university=university, name="Computing")
        profile = StudentProfile.objects.create(user=self.student, department=department)
        JobApplication.objects.create(job=self.published_job, candidate=profile)
        AuditEvent.objects.create(
            actor=self.admin,
            action="job_status_updated",
            entity_type="job",
            entity_id=str(self.published_job.pk),
            metadata={"status": {"from": "draft", "to": "published"}},
        )

    def authenticate(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def test_admin_receives_aggregate_counts_and_seven_day_activity(self):
        self.authenticate(self.admin)
        response = self.client.get("/api/v1/admin/analytics/summary/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["users"]["total"], 3)
        self.assertEqual(response.data["users"]["students"], 1)
        self.assertEqual(response.data["companies"]["total"], 1)
        self.assertEqual(response.data["jobs"]["total"], 2)
        self.assertEqual(response.data["jobs"]["published"], 1)
        self.assertEqual(response.data["applications"]["total"], 1)
        self.assertEqual(response.data["applications"]["by_status"][JobApplication.Status.SUBMITTED], 1)
        self.assertEqual(response.data["recent_activity"]["audit_events"], 1)
        self.assertEqual(len(response.data["recent_activity"]["daily"]), 7)
        today = timezone.localdate().isoformat()
        today_row = next(row for row in response.data["recent_activity"]["daily"] if row["date"] == today)
        self.assertEqual(today_row["applications"], 1)
        self.assertEqual(today_row["jobs"], 2)
        self.assertNotIn("email", str(response.data))
        self.assertNotIn("description", str(response.data))

    def test_only_administrators_can_view_analytics(self):
        anonymous = self.client.get("/api/v1/admin/analytics/summary/")
        self.authenticate(self.student)
        student_response = self.client.get("/api/v1/admin/analytics/summary/")
        self.authenticate(self.recruiter)
        recruiter_response = self.client.get("/api/v1/admin/analytics/summary/")

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(student_response.status_code, 403)
        self.assertEqual(recruiter_response.status_code, 403)
