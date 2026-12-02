from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.companies.models import Company
from apps.jobs.models import Job, JobSkill
from apps.profiles.models import (
    Department,
    ProfileSkill,
    Skill,
    StudentProfile,
    University,
)


class LocalJobMatchingAPITests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            "student@example.com", "StrongPassword123!", full_name="Student",
            role=User.Role.STUDENT,
        )
        self.recruiter = User.objects.create_user(
            "recruiter@example.com", "StrongPassword123!", full_name="Recruiter",
            role=User.Role.RECRUITER,
        )
        university = University.objects.create(name="Example University")
        department = Department.objects.create(university=university, name="Computing")
        self.profile = StudentProfile.objects.create(
            user=self.student, department=department, headline="Python developer",
            summary="Interested in building Django web applications.",
        )
        python = Skill.objects.create(name="Python")
        django = Skill.objects.create(name="Django")
        self.missing_skill = Skill.objects.create(name="Kubernetes")
        ProfileSkill.objects.create(
            profile=self.profile, skill=python,
            proficiency=ProfileSkill.Proficiency.ADVANCED,
        )
        ProfileSkill.objects.create(
            profile=self.profile, skill=django,
            proficiency=ProfileSkill.Proficiency.INTERMEDIATE,
        )
        self.company = Company.objects.create(name="Example Corp")
        self.matching_job = self._job("Python Developer", "Build Django web applications.")
        JobSkill.objects.create(
            job=self.matching_job, skill=python,
            requirement_type=JobSkill.RequirementType.REQUIRED,
        )
        JobSkill.objects.create(
            job=self.matching_job, skill=django,
            requirement_type=JobSkill.RequirementType.REQUIRED,
        )
        JobSkill.objects.create(
            job=self.matching_job, skill=self.missing_skill,
            requirement_type=JobSkill.RequirementType.PREFERRED,
        )
        self.other_job = self._job("Cloud Engineer", "Manage cloud infrastructure.")
        cloud = Skill.objects.create(name="Cloud")
        JobSkill.objects.create(
            job=self.other_job, skill=cloud,
            requirement_type=JobSkill.RequirementType.REQUIRED,
        )

    def _job(self, title, description, status=Job.Status.PUBLISHED):
        return Job.objects.create(
            company=self.company,
            created_by=self.recruiter,
            title=title,
            description=description,
            employment_type=Job.EmploymentType.FULL_TIME,
            status=status,
        )

    def _authenticate(self, user=None):
        user = user or self.student
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")

    def test_recommendations_rank_relevant_public_jobs_and_return_factors(self):
        self._job("Draft Python Developer", "Django work", status=Job.Status.DRAFT)
        self._authenticate()

        response = self.client.get("/api/v1/candidate/recommendations/jobs/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        rows = response.data["results"]
        self.assertEqual(rows[0]["job"]["id"], self.matching_job.id)
        self.assertEqual(rows[0]["matched_required_skills"], ["Django", "Python"])
        self.assertEqual(rows[0]["missing_required_skills"], [])
        self.assertEqual(rows[0]["matched_preferred_skills"], [])
        self.assertEqual(rows[0]["score_factors"]["required_skill_match"], 80)
        self.assertIn("text_similarity", rows[0]["score_factors"])

    def test_skill_gap_compares_profile_to_a_public_job(self):
        self._authenticate()

        response = self.client.post(
            "/api/v1/candidate/skill-gap/", {"job_id": self.matching_job.id}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["job"]["id"], self.matching_job.id)
        self.assertEqual(response.data["matched_required_skills"], ["Django", "Python"])
        self.assertEqual(response.data["missing_required_skills"], [])

    def test_skill_gap_hides_unpublished_jobs_and_validates_input(self):
        draft = self._job("Draft role", "Private", status=Job.Status.DRAFT)
        self._authenticate()

        missing_job = self.client.post("/api/v1/candidate/skill-gap/", {}, format="json")
        hidden_job = self.client.post(
            "/api/v1/candidate/skill-gap/", {"job_id": draft.id}, format="json"
        )

        self.assertEqual(missing_job.status_code, 400)
        self.assertEqual(hidden_job.status_code, 404)

    def test_matching_endpoints_require_student_role_and_authentication(self):
        anonymous = self.client.get("/api/v1/candidate/recommendations/jobs/")
        self._authenticate(self.recruiter)
        recruiter = self.client.post(
            "/api/v1/candidate/skill-gap/", {"job_id": self.matching_job.id}, format="json"
        )

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(recruiter.status_code, 403)

    def test_recommendations_require_an_own_profile(self):
        self.profile.delete()
        self._authenticate()

        response = self.client.get("/api/v1/candidate/recommendations/jobs/")

        self.assertEqual(response.status_code, 404)
