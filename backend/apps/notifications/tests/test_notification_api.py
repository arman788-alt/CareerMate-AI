from datetime import timedelta
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.applications.models import JobApplication
from apps.companies.models import Company, CompanyMembership
from apps.jobs.models import Job
from apps.notifications.models import Notification
from apps.profiles.models import Department, Resume, StudentProfile, University


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class NotificationApiTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.client = APIClient()
        self.owner = self.create_user(
            "owner@example.com",
            "Company Owner",
            User.Role.RECRUITER,
        )
        self.recruiter = self.create_user(
            "recruiter@example.com",
            "Team Recruiter",
            User.Role.RECRUITER,
        )
        self.viewer = self.create_user(
            "viewer@example.com",
            "Company Viewer",
            User.Role.RECRUITER,
        )
        self.inactive_recruiter = self.create_user(
            "inactive@example.com",
            "Inactive Recruiter",
            User.Role.RECRUITER,
            is_active=False,
        )
        self.company = Company.objects.create(name="Example Company")
        self.add_member(self.owner, CompanyMembership.Role.OWNER)
        self.add_member(self.recruiter, CompanyMembership.Role.RECRUITER)
        self.add_member(self.viewer, CompanyMembership.Role.VIEWER)
        self.add_member(
            self.inactive_recruiter,
            CompanyMembership.Role.RECRUITER,
            is_active=False,
        )
        self.job = self.create_job()
        self.student = self.create_user("student@example.com", "Student Applicant")
        self.profile = self.create_profile(self.student)
        self.resume = self.create_resume(self.profile)
        self.client.force_authenticate(self.student)

    def create_user(self, email, full_name, role=User.Role.STUDENT, is_active=True):
        return User.objects.create_user(
            email=email,
            full_name=full_name,
            password="CareerMate!Pass2026",
            role=role,
            is_active=is_active,
        )

    def add_member(self, user, role, is_active=True):
        return CompanyMembership.objects.create(
            company=self.company,
            user=user,
            role=role,
            is_active=is_active,
        )

    def create_profile(self, user):
        university, _ = University.objects.get_or_create(name="Example University")
        department, _ = Department.objects.get_or_create(
            university=university,
            name="Computer Science",
        )
        return StudentProfile.objects.create(user=user, department=department)

    def create_job(self, title="Backend Engineer"):
        return Job.objects.create(
            company=self.company,
            created_by=self.owner,
            title=title,
            description="Build useful software.",
            education_requirements="Bachelor's degree or equivalent.",
            employment_type=Job.EmploymentType.FULL_TIME,
            work_mode=Job.WorkMode.REMOTE,
            application_deadline=timezone.localdate() + timedelta(days=20),
            status=Job.Status.PUBLISHED,
            published_at=timezone.now(),
        )

    def create_resume(self, profile, filename="student-resume.pdf"):
        uploaded_file = SimpleUploadedFile(
            filename,
            b"%PDF-1.7\nTest resume file",
            content_type="application/pdf",
        )
        return Resume.objects.create(
            profile=profile,
            file=uploaded_file,
            original_filename=filename,
        )

    def apply(self, job=None):
        job = job or self.job
        return self.client.post(
            f"/api/v1/jobs/{job.id}/applications/",
            {"resume": self.resume.id},
            format="json",
        )

    def test_new_application_notifies_only_the_active_hiring_team(self):
        response = self.apply()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        notifications = Notification.objects.filter(
            notification_type=Notification.Type.APPLICATION_SUBMITTED,
        )
        self.assertEqual(
            set(notifications.values_list("recipient__email", flat=True)),
            {"owner@example.com", "recruiter@example.com"},
        )
        self.assertFalse(notifications.filter(recipient=self.viewer).exists())
        self.assertFalse(notifications.filter(recipient=self.inactive_recruiter).exists())
        self.assertFalse(notifications.filter(recipient=self.student).exists())
        self.assertIn("Backend Engineer", notifications.first().message)
        self.assertIn("Student Applicant", notifications.first().message)
        self.assertEqual(
            notifications.first().application_id,
            response.data["id"],
        )

    def test_candidate_is_notified_when_a_recruiter_changes_the_status(self):
        application = self.apply()
        self.client.force_authenticate(self.owner)

        response = self.client.patch(
            f"/api/v1/recruiter/applications/{application.data['id']}/status/",
            {"status": JobApplication.Status.UNDER_REVIEW},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        candidate_notification = Notification.objects.get(
            recipient=self.student,
            notification_type=Notification.Type.APPLICATION_STATUS_CHANGED,
        )
        self.assertIn("under review", candidate_notification.message)
        self.assertFalse(candidate_notification.is_read)
        self.assertEqual(
            Notification.objects.filter(recipient=self.recruiter).count(),
            1,
        )

    def test_candidate_withdrawal_notifies_the_hiring_team(self):
        application = self.apply()

        response = self.client.post(
            f"/api/v1/candidate/applications/{application.data['id']}/withdraw/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Notification.objects.filter(recipient=self.student).exists())
        team_notifications = Notification.objects.filter(
            notification_type=Notification.Type.APPLICATION_STATUS_CHANGED,
        )
        self.assertEqual(
            set(team_notifications.values_list("recipient__email", flat=True)),
            {"owner@example.com", "recruiter@example.com"},
        )
        self.assertIn("withdrawn", team_notifications.first().message)

    def test_notifications_are_scoped_to_the_authenticated_user(self):
        application = self.apply()
        owner_notification = Notification.objects.get(recipient=self.owner)

        self.client.force_authenticate(self.owner)
        owner_list = self.client.get("/api/v1/notifications/")
        self.client.force_authenticate(self.student)
        student_list = self.client.get("/api/v1/notifications/")
        denied_read = self.client.post(
            f"/api/v1/notifications/{owner_notification.id}/read/"
        )

        self.assertEqual(owner_list.status_code, status.HTTP_200_OK)
        self.assertEqual(owner_list.data["count"], 1)
        self.assertEqual(student_list.data["count"], 0)
        self.assertEqual(denied_read.status_code, status.HTTP_404_NOT_FOUND)
        owner_notification.refresh_from_db()
        self.assertFalse(owner_notification.is_read)

        self.client.force_authenticate(self.owner)
        detail = self.client.get(
            f"/api/v1/notifications/?is_read=false"
        )
        self.assertEqual(detail.data["count"], 1)
        self.assertEqual(detail.data["results"][0]["application_id"], application.data["id"])

        self.client.force_authenticate(None)
        unauthenticated = self.client.get("/api/v1/notifications/")
        self.assertEqual(unauthenticated.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_mark_read_and_read_all_update_only_own_notifications(self):
        self.apply()
        Notification.objects.create(
            recipient=self.owner,
            actor=self.student,
            application=JobApplication.objects.get(),
            notification_type=Notification.Type.APPLICATION_STATUS_CHANGED,
            message="A second notification.",
        )
        self.client.force_authenticate(self.owner)

        unread_before = self.client.get("/api/v1/notifications/unread-count/")
        notification = Notification.objects.filter(recipient=self.owner).first()
        read = self.client.post(f"/api/v1/notifications/{notification.id}/read/")
        unread_after_one = self.client.get("/api/v1/notifications/unread-count/")
        read_all = self.client.post("/api/v1/notifications/read-all/")
        unread_after_all = self.client.get("/api/v1/notifications/unread-count/")

        self.assertEqual(unread_before.data["unread_count"], 2)
        self.assertEqual(read.status_code, status.HTTP_200_OK)
        self.assertTrue(read.data["is_read"])
        self.assertIsNotNone(read.data["read_at"])
        self.assertEqual(unread_after_one.data["unread_count"], 1)
        self.assertEqual(read_all.status_code, status.HTTP_200_OK)
        self.assertEqual(read_all.data["updated"], 1)
        self.assertEqual(unread_after_all.data["unread_count"], 0)
