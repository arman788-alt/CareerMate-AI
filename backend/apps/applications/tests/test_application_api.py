from datetime import timedelta
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.applications.models import ApplicationStatusHistory, JobApplication
from apps.companies.models import Company, CompanyMembership
from apps.jobs.models import Job, JobSkill
from apps.profiles.models import Department, Resume, Skill, StudentProfile, University


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class ApplicationApiTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.client = APIClient()
        self.recruiter = self.create_user(
            "recruiter@example.com",
            "Recruiter",
            User.Role.RECRUITER,
        )
        self.company = Company.objects.create(name="Example Company")
        CompanyMembership.objects.create(
            company=self.company,
            user=self.recruiter,
            role=CompanyMembership.Role.OWNER,
        )
        self.job = self.create_job(self.company, self.recruiter, "Backend Engineer")
        self.student = self.create_user("student@example.com", "Student")
        self.profile = self.create_profile(self.student)
        self.resume = self.create_resume(self.profile)
        self.client.force_authenticate(self.student)

    def create_user(self, email, full_name, role=User.Role.STUDENT):
        return User.objects.create_user(
            email=email,
            full_name=full_name,
            password="CareerMate!Pass2026",
            role=role,
        )

    def create_profile(self, user):
        university, _ = University.objects.get_or_create(name="Example University")
        department, _ = Department.objects.get_or_create(
            university=university,
            name="Computer Science",
        )
        return StudentProfile.objects.create(user=user, department=department)

    def create_job(self, company, recruiter, title):
        job = Job.objects.create(
            company=company,
            created_by=recruiter,
            title=title,
            description="Build useful software.",
            education_requirements="Bachelor's degree or equivalent.",
            employment_type=Job.EmploymentType.FULL_TIME,
            work_mode=Job.WorkMode.REMOTE,
            application_deadline=timezone.localdate() + timedelta(days=20),
            status=Job.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        JobSkill.objects.create(
            job=job,
            skill=Skill.objects.get_or_create(name="Python")[0],
            requirement_type=JobSkill.RequirementType.REQUIRED,
        )
        return job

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

    def apply(self, job=None, **payload):
        job = job or self.job
        payload.setdefault("resume", self.resume.id)
        return self.client.post(
            f"/api/v1/jobs/{job.id}/applications/",
            payload,
            format="json",
        )

    def test_student_can_apply_once_and_view_application_history(self):
        created = self.apply(cover_letter="I am interested in this role.")
        duplicate = self.apply()
        history = self.client.get("/api/v1/candidate/applications/")
        detail = self.client.get(f"/api/v1/candidate/applications/{created.data['id']}/")

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["status"], JobApplication.Status.SUBMITTED)
        self.assertEqual(len(created.data["status_history"]), 1)
        self.assertEqual(duplicate.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(history.data["count"], 1)
        self.assertEqual(detail.data["job"]["title"], "Backend Engineer")

    def test_application_requires_a_resume_owned_by_the_student(self):
        no_resume = self.client.post(
            f"/api/v1/jobs/{self.job.id}/applications/",
            {},
            format="json",
        )
        another_student = self.create_user("another@example.com", "Another Student")
        another_profile = self.create_profile(another_student)
        another_resume = self.create_resume(another_profile, "another-resume.pdf")
        other_resume = self.apply(resume=another_resume.id)

        self.assertEqual(no_resume.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(other_resume.status_code, status.HTTP_400_BAD_REQUEST)

    def test_closed_or_expired_jobs_do_not_accept_applications(self):
        self.job.status = Job.Status.CLOSED
        self.job.save(update_fields=("status",))

        closed_response = self.apply()

        self.assertEqual(closed_response.status_code, status.HTTP_404_NOT_FOUND)

        self.job.status = Job.Status.PUBLISHED
        self.job.application_deadline = timezone.localdate() - timedelta(days=1)
        self.job.save(update_fields=("status", "application_deadline"))
        expired_response = self.apply()

        self.assertEqual(expired_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_recruiter_can_list_applicants_and_update_status(self):
        application = self.apply()
        self.client.force_authenticate(self.recruiter)

        applicants = self.client.get(
            f"/api/v1/recruiter/jobs/{self.job.id}/applications/"
        )
        detail = self.client.get(
            f"/api/v1/recruiter/applications/{application.data['id']}/"
        )
        update = self.client.patch(
            f"/api/v1/recruiter/applications/{application.data['id']}/status/",
            {"status": JobApplication.Status.UNDER_REVIEW},
            format="json",
        )

        self.assertEqual(applicants.status_code, status.HTTP_200_OK)
        self.assertEqual(applicants.data["count"], 1)
        self.assertEqual(detail.data["candidate"]["full_name"], "Student")
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data["status"], JobApplication.Status.UNDER_REVIEW)
        self.assertEqual(len(update.data["status_history"]), 2)

        self.client.force_authenticate(self.student)
        student_history = self.client.get(
            f"/api/v1/candidate/applications/{application.data['id']}/"
        )
        self.assertEqual(student_history.data["status"], JobApplication.Status.UNDER_REVIEW)
        self.assertEqual(len(student_history.data["status_history"]), 2)

    def test_recruiter_can_download_resume_for_an_authorized_application(self):
        application = self.apply()
        self.client.force_authenticate(self.recruiter)

        response = self.client.get(
            f"/api/v1/recruiter/applications/{application.data['id']}/resume/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(response.streaming_content), b"%PDF-1.7\nTest resume file")

    def test_invalid_status_transition_is_rejected(self):
        application = self.apply()
        self.client.force_authenticate(self.recruiter)

        response = self.client.patch(
            f"/api/v1/recruiter/applications/{application.data['id']}/status/",
            {"status": JobApplication.Status.HIRED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ApplicationStatusHistory.objects.count(), 1)

    def test_student_can_withdraw_an_open_application(self):
        application = self.apply()

        response = self.client.post(
            f"/api/v1/candidate/applications/{application.data['id']}/withdraw/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], JobApplication.Status.WITHDRAWN)
        self.assertEqual(len(response.data["status_history"]), 2)

    def test_recruiter_cannot_view_or_change_another_company_applications(self):
        other_recruiter = self.create_user(
            "other-recruiter@example.com",
            "Other Recruiter",
            User.Role.RECRUITER,
        )
        other_company = Company.objects.create(name="Other Company")
        CompanyMembership.objects.create(
            company=other_company,
            user=other_recruiter,
            role=CompanyMembership.Role.OWNER,
        )
        other_job = self.create_job(other_company, other_recruiter, "Private Job")
        application = self.apply(other_job)

        self.client.force_authenticate(self.recruiter)
        detail = self.client.get(
            f"/api/v1/recruiter/applications/{application.data['id']}/"
        )
        status_update = self.client.patch(
            f"/api/v1/recruiter/applications/{application.data['id']}/status/",
            {"status": JobApplication.Status.REJECTED},
            format="json",
        )
        resume_download = self.client.get(
            f"/api/v1/recruiter/applications/{application.data['id']}/resume/"
        )
        applicant_list = self.client.get(
            f"/api/v1/recruiter/jobs/{other_job.id}/applications/"
        )

        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(status_update.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(resume_download.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(applicant_list.data["count"], 0)

    def test_archiving_a_job_preserves_its_application_history(self):
        application = self.apply()
        self.client.force_authenticate(self.recruiter)

        response = self.client.delete(f"/api/v1/recruiter/jobs/{self.job.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Job.objects.get(pk=self.job.id).status, Job.Status.ARCHIVED)
        self.assertTrue(JobApplication.objects.filter(pk=application.data["id"]).exists())
        self.assertTrue(
            ApplicationStatusHistory.objects.filter(
                application_id=application.data["id"]
            ).exists()
        )

    def test_candidate_cannot_read_another_students_application(self):
        application = self.apply()
        another_student = self.create_user("another@example.com", "Another Student")
        self.create_profile(another_student)
        self.client.force_authenticate(another_student)

        response = self.client.get(
            f"/api/v1/candidate/applications/{application.data['id']}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_role_boundaries_block_student_and_recruiter_misuse(self):
        self.client.force_authenticate(self.recruiter)
        recruiter_apply = self.client.post(
            f"/api/v1/jobs/{self.job.id}/applications/",
            {},
            format="json",
        )
        self.client.force_authenticate(self.recruiter)
        recruiter_history = self.client.get("/api/v1/candidate/applications/")

        self.assertEqual(recruiter_apply.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(recruiter_history.status_code, status.HTTP_403_FORBIDDEN)
