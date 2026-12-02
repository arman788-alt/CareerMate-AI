from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.companies.models import Company, CompanyMembership


@override_settings(PASSWORD_HASHERS=("django.contrib.auth.hashers.MD5PasswordHasher",))
class CompanyMemberApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = self.create_recruiter("owner@example.com", "Company Owner")
        self.company = Company.objects.create(name="Example Technology")
        CompanyMembership.objects.create(
            company=self.company,
            user=self.owner,
            role=CompanyMembership.Role.OWNER,
        )
        self.client.force_authenticate(self.owner)
        self.members_url = f"/api/v1/companies/{self.company.id}/members/"

    def create_recruiter(self, email, full_name, is_active=True):
        return User.objects.create_user(
            email=email,
            full_name=full_name,
            password="CareerMate!Pass2026",
            role=User.Role.RECRUITER,
            is_active=is_active,
        )

    def add_member(self, recruiter, role=CompanyMembership.Role.RECRUITER):
        return CompanyMembership.objects.create(
            company=self.company,
            user=recruiter,
            role=role,
        )

    def test_owner_can_list_company_members(self):
        recruiter = self.create_recruiter("member@example.com", "Team Member")
        self.add_member(recruiter)

        response = self.client.get(self.members_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        emails = {member["email"] for member in response.data["results"]}
        self.assertEqual(emails, {"owner@example.com", "member@example.com"})

    def test_owner_can_add_an_existing_recruiter(self):
        self.create_recruiter("new@example.com", "New Recruiter")

        response = self.client.post(
            self.members_url,
            {"email": "  NEW@example.com ", "role": "recruiter"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["email"], "new@example.com")
        self.assertEqual(response.data["role"], CompanyMembership.Role.RECRUITER)
        self.assertTrue(
            CompanyMembership.objects.filter(
                company=self.company,
                user__email="new@example.com",
            ).exists()
        )

    def test_cannot_add_an_unknown_or_student_account(self):
        User.objects.create_user(
            email="student@example.com",
            full_name="Student User",
            password="CareerMate!Pass2026",
            role=User.Role.STUDENT,
        )

        unknown_response = self.client.post(
            self.members_url,
            {"email": "missing@example.com"},
            format="json",
        )
        student_response = self.client.post(
            self.members_url,
            {"email": "student@example.com"},
            format="json",
        )

        self.assertEqual(unknown_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", unknown_response.data)
        self.assertEqual(student_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CompanyMembership.objects.filter(company=self.company).count(), 1)

    def test_cannot_add_the_same_recruiter_twice(self):
        recruiter = self.create_recruiter("member@example.com", "Team Member")
        self.add_member(recruiter)

        response = self.client.post(
            self.members_url,
            {"email": "member@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            CompanyMembership.objects.filter(company=self.company, user=recruiter).count(),
            1,
        )

    def test_non_owner_and_outsider_cannot_manage_the_team(self):
        member = self.create_recruiter("member@example.com", "Team Member")
        self.add_member(member)
        outsider = self.create_recruiter("outsider@example.com", "Outsider")

        self.client.force_authenticate(member)
        member_list = self.client.get(self.members_url)
        self.client.force_authenticate(outsider)
        outsider_list = self.client.get(self.members_url)

        self.assertEqual(member_list.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(outsider_list.status_code, status.HTTP_404_NOT_FOUND)

    def test_owner_can_change_member_role_and_deactivate_them(self):
        member = self.create_recruiter("member@example.com", "Team Member")
        membership = self.add_member(member)
        detail_url = f"{self.members_url}{membership.id}/"

        role_response = self.client.patch(
            detail_url,
            {"role": CompanyMembership.Role.VIEWER},
            format="json",
        )
        active_response = self.client.patch(
            detail_url,
            {"is_active": False},
            format="json",
        )

        self.assertEqual(role_response.status_code, status.HTTP_200_OK)
        self.assertEqual(role_response.data["role"], CompanyMembership.Role.VIEWER)
        self.assertEqual(active_response.status_code, status.HTTP_200_OK)
        self.assertFalse(active_response.data["is_active"])

    def test_owner_can_remove_a_member(self):
        member = self.create_recruiter("member@example.com", "Team Member")
        membership = self.add_member(member)

        response = self.client.delete(f"{self.members_url}{membership.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(CompanyMembership.objects.filter(pk=membership.pk).exists())

    def test_company_must_keep_at_least_one_active_owner(self):
        owner_membership = CompanyMembership.objects.get(
            company=self.company,
            user=self.owner,
        )
        detail_url = f"{self.members_url}{owner_membership.id}/"

        demote_response = self.client.patch(
            detail_url,
            {"role": CompanyMembership.Role.RECRUITER},
            format="json",
        )
        deactivate_response = self.client.patch(
            detail_url,
            {"is_active": False},
            format="json",
        )
        delete_response = self.client.delete(detail_url)

        self.assertEqual(demote_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(deactivate_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(delete_response.status_code, status.HTTP_400_BAD_REQUEST)
        owner_membership.refresh_from_db()
        self.assertEqual(owner_membership.role, CompanyMembership.Role.OWNER)
        self.assertTrue(owner_membership.is_active)

    def test_owner_can_be_demoted_when_another_owner_exists(self):
        second_owner = self.create_recruiter("second@example.com", "Second Owner")
        self.add_member(second_owner, role=CompanyMembership.Role.OWNER)
        first_membership = CompanyMembership.objects.get(
            company=self.company,
            user=self.owner,
        )

        response = self.client.patch(
            f"{self.members_url}{first_membership.id}/",
            {"role": CompanyMembership.Role.RECRUITER},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["role"], CompanyMembership.Role.RECRUITER)
