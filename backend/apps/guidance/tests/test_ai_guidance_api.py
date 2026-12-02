from unittest.mock import patch

from django.core.files.base import ContentFile
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.companies.models import Company, CompanyMembership
from apps.jobs.models import Job
from apps.profiles.models import Department, Resume, University


class FakeProvider:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate_json(self, system_prompt, user_payload):
        self.calls.append((system_prompt, user_payload))
        return self.response


@override_settings(REST_FRAMEWORK={
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_THROTTLE_CLASSES": (),
    "DEFAULT_THROTTLE_RATES": {"ai_guidance": "10000/minute"},
})
class AIGuidanceAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.student = User.objects.create_user(
            "student@example.com", "StrongPassword123!", full_name="Student", role=User.Role.STUDENT
        )
        self.recruiter = User.objects.create_user(
            "recruiter@example.com", "StrongPassword123!", full_name="Recruiter", role=User.Role.RECRUITER
        )
        university = University.objects.create(name="Example University")
        department = Department.objects.create(university=university, name="Computing")
        from apps.profiles.models import StudentProfile
        self.profile = StudentProfile.objects.create(user=self.student, department=department)
        self.resume = Resume.objects.create(
            profile=self.profile,
            file=ContentFile(b"%PDF-1.4 test", name="resume.pdf"),
            original_filename="resume.pdf",
        )
        company = Company.objects.create(name="Example Corp")
        CompanyMembership.objects.create(company=company, user=self.recruiter, role=CompanyMembership.Role.OWNER)
        self.job = Job.objects.create(
            company=company,
            created_by=self.recruiter,
            title="Junior Developer",
            description="Build software.",
            employment_type=Job.EmploymentType.FULL_TIME,
            status=Job.Status.PUBLISHED,
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(self.student)}")

    def _responses(self):
        return {
            "resume_analysis": {
                "summary": "Clear foundation.", "strengths": ["Projects"],
                "improvement_areas": ["Add outcomes"], "skills_detected": ["Python"],
                "target_role_fit": "A reasonable junior fit.",
            },
            "career_guidance": {
                "career_paths": [{"title": "Backend developer", "reason": "Relevant interests.", "skills_to_develop": ["Django"]}],
                "next_steps": ["Build a small API."],
            },
            "learning_roadmap": {
                "target_role": "Backend developer", "steps": [{
                    "week": 1, "focus": "HTTP", "skills": ["REST"], "activities": ["Build an endpoint."],
                }],
            },
            "resume_improvement": {
                "suggestions": [{"section": "Projects", "issue": "No outcome", "suggestion": "Add a measurable result."}],
                "rewritten_bullets": ["Built a project."],
            },
            "job_resume_comparison": {
                "match_summary": "Some relevant evidence.", "matched_skills": ["Python"],
                "missing_skills": ["Testing"], "education_match": "Relevant study.",
                "experience_match": "Entry level appropriate.", "suggested_actions": ["Add tests to a project."],
            },
        }

    @patch("apps.guidance.views.extract_resume_text", return_value="Python project; [email removed]")
    @patch("apps.guidance.services._provider")
    def test_each_ai_feature_uses_mock_provider(self, provider_factory, resume_text):
        provider = FakeProvider(self._responses()["resume_analysis"])
        provider_factory.return_value = provider
        response = self.client.post("/api/v1/candidate/ai/resume-analysis/", {
            "resume_id": self.resume.pk, "target_role": "Backend developer",
            "consent_to_external_ai": True,
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["skills_detected"], ["Python"])
        sent_payload = provider.calls[0][1]
        self.assertNotIn("student@example.com", str(sent_payload))

        endpoints = [
            ("/api/v1/candidate/career-recommendations/", {"question": "What should I learn?", "consent_to_external_ai": True}, "career_guidance"),
            ("/api/v1/candidate/ai/learning-roadmap/", {"target_role": "Backend developer", "consent_to_external_ai": True}, "learning_roadmap"),
            ("/api/v1/candidate/ai/resume-improvement/", {"resume_id": self.resume.pk, "consent_to_external_ai": True}, "resume_improvement"),
            ("/api/v1/candidate/ai/job-resume-comparison/", {"resume_id": self.resume.pk, "job_id": self.job.pk, "consent_to_external_ai": True}, "job_resume_comparison"),
        ]
        for url, payload, feature in endpoints:
            provider.response = self._responses()[feature]
            result = self.client.post(url, payload, format="json")
            self.assertEqual(result.status_code, 200, result.data)
            self.assertGreaterEqual(len(provider.calls), 2)

    @patch("apps.guidance.services._provider")
    def test_rejects_invalid_provider_shape(self, provider_factory):
        provider_factory.return_value = FakeProvider({"unexpected": "value"})
        response = self.client.post("/api/v1/candidate/career-recommendations/", {
            "consent_to_external_ai": True,
        }, format="json")
        self.assertEqual(response.status_code, 502)

    def test_recruiter_cannot_use_student_ai_endpoint(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(self.recruiter)}")
        response = self.client.post("/api/v1/candidate/career-recommendations/", {}, format="json")
        self.assertEqual(response.status_code, 403)

    @patch("apps.guidance.views.extract_resume_text", return_value="resume")
    @patch("apps.guidance.services._provider")
    def test_student_cannot_use_another_students_resume(self, provider_factory, resume_text):
        other = User.objects.create_user(
            "other@example.com", "StrongPassword123!", full_name="Other", role=User.Role.STUDENT
        )
        response = self.client.post("/api/v1/candidate/ai/resume-analysis/", {
            "resume_id": Resume.objects.create(
                profile=type(self.profile).objects.create(user=other, department=self.profile.department),
                file=ContentFile(b"%PDF-1.4 other", name="other.pdf"), original_filename="other.pdf",
            ).pk,
            "consent_to_external_ai": True,
        }, format="json")
        self.assertEqual(response.status_code, 404)
        provider_factory.assert_not_called()

    def test_input_limits_are_validated(self):
        response = self.client.post("/api/v1/candidate/career-recommendations/", {
            "question": "x" * 1201,
            "consent_to_external_ai": True,
        }, format="json")
        self.assertEqual(response.status_code, 400)

    @patch("apps.guidance.services._provider")
    def test_ai_does_not_send_data_without_explicit_consent(self, provider_factory):
        response = self.client.post("/api/v1/candidate/ai/resume-analysis/", {
            "resume_id": self.resume.pk,
            "consent_to_external_ai": False,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        missing_consent = self.client.post("/api/v1/candidate/ai/resume-analysis/", {
            "resume_id": self.resume.pk,
        }, format="json")
        self.assertEqual(missing_consent.status_code, 400)
        provider_factory.assert_not_called()

    @override_settings(AI_PROVIDER_MODE="mock")
    def test_mock_mode_serves_guidance_without_external_provider(self):
        response = self.client.post("/api/v1/candidate/career-recommendations/", {
            "question": "What should I learn?",
            "consent_to_external_ai": True,
        }, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["career_paths"][0]["title"], "Software developer")

    @patch("apps.guidance.services._provider")
    def test_career_guidance_reuses_short_lived_user_scoped_cache(self, provider_factory):
        provider = FakeProvider(self._responses()["career_guidance"])
        provider_factory.return_value = provider
        payload = {"question": "What should I learn?", "consent_to_external_ai": True}

        first = self.client.post("/api/v1/candidate/career-recommendations/", payload, format="json")
        second = self.client.post("/api/v1/candidate/career-recommendations/", payload, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(len(provider.calls), 1)

    def test_resume_sanitizer_removes_direct_contact_details(self):
        from apps.guidance.services import clean_text
        sanitized = clean_text("Contact student@example.com or +1 555 123 4567")
        self.assertNotIn("student@example.com", sanitized)
        self.assertNotIn("555 123 4567", sanitized)
