import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.profiles.models import Department, StudentProfile, University


class ProfileTestDataMixin:
    profile_url = "/api/v1/candidate/profile/"

    def create_user(self, email="student@example.com", role=User.Role.STUDENT):
        return User.objects.create_user(
            email=email,
            full_name="Alex Student",
            password="CareerMate!Pass2026",
            role=role,
        )

    def create_profile(self, user):
        university, _ = University.objects.get_or_create(name="North University")
        department, _ = Department.objects.get_or_create(
            university=university,
            name="Computer Science",
        )
        return StudentProfile.objects.create(
            user=user,
            department=department,
            location="Dhaka",
            cgpa="3.75",
            graduation_year=2026,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class StudentProfileApiTests(ProfileTestDataMixin, TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = self.create_user()
        self.authenticate(self.user)

    def test_student_can_create_and_retrieve_own_profile(self):
        response = self.client.post(
            self.profile_url,
            {
                "university_name": "North University",
                "department_name": "Computer Science",
                "phone_number": "+8801700000000",
                "location": "Dhaka",
                "cgpa": "3.75",
                "graduation_year": 2026,
                "career_interests": ["Backend Engineering", "Data Science"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["university"], "North University")
        self.assertEqual(response.data["department"], "Computer Science")
        self.assertEqual(response.data["full_name"], self.user.full_name)
        self.assertEqual(response.data["career_interests"], ["Backend Engineering", "Data Science"])

        retrieved = self.client.get(self.profile_url)
        self.assertEqual(retrieved.status_code, status.HTTP_200_OK)
        self.assertEqual(retrieved.data["id"], response.data["id"])

    def test_profile_can_be_updated(self):
        self.create_profile(self.user)

        response = self.client.patch(
            self.profile_url,
            {
                "full_name": "Alex Updated",
                "headline": "Computer science student",
                "cgpa": "3.90",
                "career_interests": ["Backend Engineering"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["full_name"], "Alex Updated")
        self.assertEqual(response.data["cgpa"], "3.90")
        self.assertEqual(response.data["career_interests"], ["Backend Engineering"])

    def test_profile_rejects_invalid_academic_values(self):
        response = self.client.post(
            self.profile_url,
            {
                "university_name": "North University",
                "department_name": "Computer Science",
                "cgpa": "12.00",
                "graduation_year": 2099,
                "phone_number": "not a phone number",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(StudentProfile.objects.filter(user=self.user).exists())

    def test_profile_requires_university_and_department(self):
        response = self.client.post(
            self.profile_url,
            {"university_name": "North University"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_profile_cannot_be_created_twice(self):
        self.create_profile(self.user)
        response = self.client.post(
            self.profile_url,
            {
                "university_name": "North University",
                "department_name": "Computer Science",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_recruiter_cannot_access_student_profile_api(self):
        recruiter = self.create_user(
            email="recruiter@example.com",
            role=User.Role.RECRUITER,
        )
        self.authenticate(recruiter)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_profile_endpoint_requires_student_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_update_only_changes_the_signed_in_students_account(self):
        self.create_profile(self.user)
        another_student = self.create_user(email="another@example.com")
        other_profile = self.create_profile(another_student)

        response = self.client.patch(
            self.profile_url,
            {
                "full_name": "Updated Student",
                "role": User.Role.ADMINISTRATOR,
                "user": another_student.pk,
            },
            format="json",
        )

        self.user.refresh_from_db()
        another_student.refresh_from_db()
        other_profile.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.user.full_name, "Updated Student")
        self.assertEqual(self.user.role, User.Role.STUDENT)
        self.assertEqual(another_student.full_name, "Alex Student")
        self.assertEqual(other_profile.user_id, another_student.pk)


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class StudentProfileResourceApiTests(ProfileTestDataMixin, TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = self.create_user()
        self.profile = self.create_profile(self.user)
        self.authenticate(self.user)

    def test_student_can_add_update_and_remove_skill(self):
        create_response = self.client.post(
            "/api/v1/candidate/skills/",
            {"skill_name": "  Python  ", "proficiency": "advanced"},
            format="json",
        )
        skill_id = create_response.data["id"]
        duplicate_response = self.client.post(
            "/api/v1/candidate/skills/",
            {"skill_name": "python", "proficiency": "beginner"},
            format="json",
        )
        update_response = self.client.patch(
            f"/api/v1/candidate/skills/{skill_id}/",
            {"proficiency": "expert"},
            format="json",
        )
        delete_response = self.client.delete(f"/api/v1/candidate/skills/{skill_id}/")

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_response.data["skill"], "Python")
        self.assertEqual(duplicate_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data["proficiency"], "expert")
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)

    def test_student_can_manage_education_history(self):
        create_response = self.client.post(
            "/api/v1/candidate/education/",
            {
                "university_name": "North University",
                "department_name": "Computer Science",
                "qualification": "Bachelor of Science",
                "field_of_study": "Computer Science",
                "start_year": 2022,
                "graduation_year": 2026,
                "cgpa": "3.80",
                "is_current": True,
            },
            format="json",
        )
        education_id = create_response.data["id"]
        invalid_update = self.client.patch(
            f"/api/v1/candidate/education/{education_id}/",
            {"graduation_year": 2020},
            format="json",
        )
        delete_response = self.client.delete(
            f"/api/v1/candidate/education/{education_id}/"
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_response.data["university"], "North University")
        self.assertEqual(invalid_update.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)

    def test_student_can_manage_work_experience(self):
        response = self.client.post(
            "/api/v1/candidate/experience/",
            {
                "company_name": "Example Labs",
                "job_title": "Software Intern",
                "start_date": "2024-01-01",
                "end_date": "2023-12-01",
            },
            format="json",
        )
        valid = self.client.post(
            "/api/v1/candidate/experience/",
            {
                "company_name": "Example Labs",
                "job_title": "Software Intern",
                "start_date": "2024-01-01",
                "is_current": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(valid.status_code, status.HTTP_201_CREATED)

    def test_student_can_manage_projects_and_portfolio_links(self):
        response = self.client.post(
            "/api/v1/candidate/projects/",
            {
                "title": "CareerMate API",
                "description": "A student career platform project.",
                "project_url": "https://example.com/careermate",
                "repository_url": "https://github.com/example/careermate",
                "skill_names": ["Django", "Python"],
            },
            format="json",
        )
        project_id = response.data["id"]
        update = self.client.patch(
            f"/api/v1/candidate/projects/{project_id}/",
            {"title": "CareerMate REST API"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["skills"], ["Django", "Python"])
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data["title"], "CareerMate REST API")

    def test_user_cannot_retrieve_another_students_education(self):
        education_response = self.client.post(
            "/api/v1/candidate/education/",
            {
                "university_name": "North University",
                "qualification": "Bachelor",
                "field_of_study": "Computing",
                "start_year": 2021,
            },
            format="json",
        )
        education_id = education_response.data["id"]
        another_student = self.create_user(email="another@example.com")
        self.create_profile(another_student)
        self.authenticate(another_student)

        response = self.client.get(f"/api/v1/candidate/education/{education_id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_retrieve_another_students_skill(self):
        skill_response = self.client.post(
            "/api/v1/candidate/skills/",
            {"skill_name": "Python", "proficiency": "advanced"},
            format="json",
        )
        another_student = self.create_user(email="another@example.com")
        self.create_profile(another_student)
        self.authenticate(another_student)

        response = self.client.get(
            f"/api/v1/candidate/skills/{skill_response.data['id']}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_read_or_change_another_students_experience_or_project(self):
        from apps.profiles.models import Project, WorkExperience

        another_student = self.create_user(email="another@example.com")
        other_profile = self.create_profile(another_student)
        experience = WorkExperience.objects.create(
            profile=other_profile,
            company_name="Private Company",
            job_title="Private Role",
            start_date="2024-01-01",
        )
        project = Project.objects.create(
            profile=other_profile,
            title="Private Project",
        )

        for endpoint in (
            f"/api/v1/candidate/experience/{experience.pk}/",
            f"/api/v1/candidate/projects/{project.pk}/",
        ):
            response = self.client.patch(endpoint, {"title": "Changed"}, format="json")
            self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        experience.refresh_from_db()
        project.refresh_from_db()
        self.assertEqual(experience.job_title, "Private Role")
        self.assertEqual(project.title, "Private Project")

    def test_recruiter_cannot_access_student_profile_resources(self):
        recruiter = self.create_user(
            email="recruiter@example.com",
            role=User.Role.RECRUITER,
        )
        self.authenticate(recruiter)

        for endpoint in (
            "/api/v1/candidate/skills/",
            "/api/v1/candidate/education/",
            "/api/v1/candidate/experience/",
            "/api/v1/candidate/projects/",
            "/api/v1/candidate/resumes/",
        ):
            response = self.client.get(endpoint)
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, endpoint)


@override_settings(
    FILE_UPLOAD_MAX_MEMORY_SIZE=1024 * 1024,
    PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",),
)
class ResumeApiTests(ProfileTestDataMixin, TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.client = APIClient()
        self.user = self.create_user()
        self.profile = self.create_profile(self.user)
        self.authenticate(self.user)

    def make_pdf(self, name="resume.pdf", content=b"%PDF-1.7\nCareerMate test PDF"):
        return SimpleUploadedFile(name, content, content_type="application/pdf")

    def test_student_can_upload_list_and_download_own_resume(self):
        upload = self.client.post(
            "/api/v1/candidate/resumes/",
            {"file": self.make_pdf("my-resume.pdf")},
            format="multipart",
        )
        resume_id = upload.data["id"]
        listed = self.client.get("/api/v1/candidate/resumes/")
        downloaded = self.client.get(
            f"/api/v1/candidate/resumes/{resume_id}/download/"
        )

        self.assertEqual(upload.status_code, status.HTTP_201_CREATED)
        self.assertEqual(upload.data["original_filename"], "my-resume.pdf")
        self.assertNotIn("file", upload.data)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(downloaded.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(downloaded.streaming_content), b"%PDF-1.7\nCareerMate test PDF")
        self.assertIn("attachment", downloaded["Content-Disposition"])

    def test_non_pdf_and_invalid_pdf_content_are_rejected(self):
        wrong_extension = self.client.post(
            "/api/v1/candidate/resumes/",
            {"file": self.make_pdf("resume.txt")},
            format="multipart",
        )
        invalid_header = self.client.post(
            "/api/v1/candidate/resumes/",
            {"file": self.make_pdf(content=b"not a PDF")},
            format="multipart",
        )

        self.assertEqual(wrong_extension.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(invalid_header.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resume_larger_than_five_megabytes_is_rejected(self):
        oversized_pdf = self.make_pdf(content=b"%PDF-" + b"x" * (5 * 1024 * 1024))

        response = self.client.post(
            "/api/v1/candidate/resumes/",
            {"file": oversized_pdf},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_student_cannot_download_another_students_resume(self):
        upload = self.client.post(
            "/api/v1/candidate/resumes/",
            {"file": self.make_pdf()},
            format="multipart",
        )
        another_student = self.create_user(email="another@example.com")
        self.create_profile(another_student)
        self.authenticate(another_student)

        response = self.client.get(
            f"/api/v1/candidate/resumes/{upload.data['id']}/download/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_resume_download_requires_student_authentication(self):
        upload = self.client.post(
            "/api/v1/candidate/resumes/",
            {"file": self.make_pdf()},
            format="multipart",
        )
        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"/api/v1/candidate/resumes/{upload.data['id']}/download/"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
