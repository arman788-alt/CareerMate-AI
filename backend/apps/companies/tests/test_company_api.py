from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.companies.models import Company, CompanyMembership


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class CompanyApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.recruiter = User.objects.create_user(
            email="owner@example.com",
            full_name="Company Owner",
            password="CareerMate!Pass2026",
            role=User.Role.RECRUITER,
        )
        self.client.force_authenticate(self.recruiter)

    def test_recruiter_can_register_company_and_become_owner(self):
        response = self.client.post(
            "/api/v1/companies/",
            {
                "name": "  Example  Technology  ",
                "description": "A software company.",
                "website": "https://example.com",
                "location": "Dhaka",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Example Technology")
        membership = CompanyMembership.objects.get(company_id=response.data["id"])
        self.assertEqual(membership.user, self.recruiter)
        self.assertEqual(membership.role, CompanyMembership.Role.OWNER)

    def test_recruiter_only_sees_companies_they_belong_to(self):
        company = Company.objects.create(name="Private Company")
        CompanyMembership.objects.create(
            company=company,
            user=self.recruiter,
            role=CompanyMembership.Role.OWNER,
        )
        other_recruiter = User.objects.create_user(
            email="other@example.com",
            full_name="Other Recruiter",
            password="CareerMate!Pass2026",
            role=User.Role.RECRUITER,
        )
        self.client.force_authenticate(other_recruiter)

        detail = self.client.get(f"/api/v1/companies/{company.id}/")
        listing = self.client.get("/api/v1/companies/")

        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(listing.data["count"], 0)

    def test_student_cannot_create_or_manage_company(self):
        student = User.objects.create_user(
            email="student@example.com",
            full_name="Student User",
            password="CareerMate!Pass2026",
            role=User.Role.STUDENT,
        )
        self.client.force_authenticate(student)

        response = self.client.post(
            "/api/v1/companies/",
            {"name": "Student Company"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Company.objects.filter(name="Student Company").exists())

    def test_company_update_requires_an_active_recruiter_membership(self):
        company = Company.objects.create(name="Owned Company")
        membership = CompanyMembership.objects.create(
            company=company,
            user=self.recruiter,
            role=CompanyMembership.Role.VIEWER,
        )

        read_response = self.client.get(f"/api/v1/companies/{company.id}/")
        update_response = self.client.patch(
            f"/api/v1/companies/{company.id}/",
            {"description": "Unauthorized update"},
            format="json",
        )
        membership.is_active = False
        membership.save(update_fields=("is_active",))
        inactive_response = self.client.get(f"/api/v1/companies/{company.id}/")

        self.assertEqual(read_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(inactive_response.status_code, status.HTTP_404_NOT_FOUND)
