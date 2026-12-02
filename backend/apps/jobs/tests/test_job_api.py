from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.companies.models import Company, CompanyMembership
from apps.jobs.models import Job, JobSkill
from apps.profiles.models import Skill


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class JobApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = User.objects.create_user(
            email="recruiter@example.com",
            full_name="Recruiter",
            password="CareerMate!Pass2026",
            role=User.Role.RECRUITER,
        )
        self.company = Company.objects.create(name="Example Company")
        CompanyMembership.objects.create(
            company=self.company,
            user=self.recruiter,
            role=CompanyMembership.Role.OWNER,
        )
        self.client.force_authenticate(self.recruiter)

    def job_data(self, **overrides):
        data = {
            "title": "Backend Engineer",
            "description": "Build APIs for our platform.",
            "required_skills": ["Python", "Django"],
            "preferred_skills": ["Docker"],
            "education_requirements": "Bachelor's degree or equivalent experience.",
            "experience_requirements": "Experience building REST APIs.",
            "minimum_experience_years": 1,
            "employment_type": "full_time",
            "experience_level": "junior",
            "work_mode": "hybrid",
            "location": "Dhaka",
            "salary_min": "50000.00",
            "salary_max": "90000.00",
            "salary_currency": "BDT",
            "application_deadline": (timezone.localdate() + timedelta(days=30)).isoformat(),
        }
        data.update(overrides)
        return data

    def create_job(self, company=None, **overrides):
        company = company or self.company
        return self.client.post(
            f"/api/v1/companies/{company.id}/jobs/",
            self.job_data(**overrides),
            format="json",
        )

    def publish_job(self, job_id):
        return self.client.post(f"/api/v1/recruiter/jobs/{job_id}/publish/")

    def test_recruiter_can_create_job_with_requirements_and_salary(self):
        response = self.create_job()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Job.Status.DRAFT)
        self.assertEqual(response.data["company"]["name"], "Example Company")
        self.assertEqual(response.data["required_skills"], ["Django", "Python"])
        self.assertEqual(response.data["preferred_skills"], ["Docker"])
        self.assertEqual(response.data["salary_currency"], "BDT")

    def test_invalid_salary_range_duplicate_skills_and_past_deadline_are_rejected(self):
        invalid_salary = self.create_job(salary_min="90000", salary_max="50000")
        duplicate_skills = self.create_job(required_skills=["Python", " python "])
        past_deadline = self.create_job(
            application_deadline=(timezone.localdate() - timedelta(days=1)).isoformat()
        )

        self.assertEqual(invalid_salary.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(duplicate_skills.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(past_deadline.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Job.objects.count(), 0)

    def test_recruiter_can_update_and_archive_own_job(self):
        created = self.create_job()
        job_id = created.data["id"]
        update = self.client.patch(
            f"/api/v1/recruiter/jobs/{job_id}/",
            {"title": "Senior Backend Engineer", "required_skills": ["Python", "Django", "SQL"]},
            format="json",
        )
        delete = self.client.delete(f"/api/v1/recruiter/jobs/{job_id}/")

        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data["required_skills"], ["Django", "Python", "SQL"])
        self.assertEqual(delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Job.objects.get(pk=job_id).status, Job.Status.ARCHIVED)

    def test_only_owner_company_recruiters_can_edit_their_jobs(self):
        created = self.create_job()
        job_id = created.data["id"]
        other_recruiter = User.objects.create_user(
            email="other@example.com",
            full_name="Other Recruiter",
            password="CareerMate!Pass2026",
            role=User.Role.RECRUITER,
        )
        self.client.force_authenticate(other_recruiter)

        response = self.client.patch(
            f"/api/v1/recruiter/jobs/{job_id}/",
            {"title": "Hijacked title"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Job.objects.get(pk=job_id).title, "Backend Engineer")

    def test_student_cannot_create_or_manage_job_postings(self):
        self.client.force_authenticate(self.recruiter)
        job = self.create_job()
        student = User.objects.create_user(
            email="student@example.com",
            full_name="Student",
            password="CareerMate!Pass2026",
            role=User.Role.STUDENT,
        )
        self.client.force_authenticate(student)

        create_response = self.create_job()
        recruiter_jobs_response = self.client.get("/api/v1/recruiter/jobs/")
        update_response = self.client.patch(
            f"/api/v1/recruiter/jobs/{job.data['id']}/",
            {"title": "Student-edited job"},
            format="json",
        )

        self.assertEqual(create_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(recruiter_jobs_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(update_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_draft_jobs_are_private_until_published(self):
        created = self.create_job()
        job_id = created.data["id"]
        student = User.objects.create_user(
            email="student@example.com",
            full_name="Student",
            password="CareerMate!Pass2026",
            role=User.Role.STUDENT,
        )
        self.client.force_authenticate(student)

        hidden = self.client.get(f"/api/v1/jobs/{job_id}/")
        listing_before = self.client.get("/api/v1/jobs/")
        self.client.force_authenticate(self.recruiter)
        published = self.publish_job(job_id)
        self.client.force_authenticate(student)
        visible = self.client.get(f"/api/v1/jobs/{job_id}/")
        listing_after = self.client.get("/api/v1/jobs/?search=Backend&employment_type=full_time")

        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(listing_before.data["count"], 0)
        self.assertEqual(published.status_code, status.HTTP_200_OK)
        self.assertEqual(visible.status_code, status.HTTP_200_OK)
        self.assertEqual(listing_after.data["count"], 1)

    def test_job_public_list_supports_search_and_filtering(self):
        first = self.create_job()
        second = self.create_job(
            title="Frontend Engineer",
            required_skills=["JavaScript", "React"],
            preferred_skills=[],
            employment_type="contract",
            location="Chattogram",
        )
        self.publish_job(first.data["id"])
        self.publish_job(second.data["id"])
        self.client.force_authenticate(None)

        response = self.client.get("/api/v1/jobs/?search=Backend&work_mode=hybrid")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Backend Engineer")

    def test_non_member_cannot_publish_job_for_another_company(self):
        job = Job.objects.create(
            company=self.company,
            created_by=self.recruiter,
            title="Private job",
            description="Private draft.",
            employment_type=Job.EmploymentType.FULL_TIME,
        )
        JobSkill.objects.create(
            job=job,
            skill=Skill.objects.create(name="Python"),
            requirement_type=JobSkill.RequirementType.REQUIRED,
        )
        outsider = User.objects.create_user(
            email="outsider@example.com",
            full_name="Outsider",
            password="CareerMate!Pass2026",
            role=User.Role.RECRUITER,
        )
        self.client.force_authenticate(outsider)

        response = self.publish_job(job.id)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        job.refresh_from_db()
        self.assertEqual(job.status, Job.Status.DRAFT)
