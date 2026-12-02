from django.test import TestCase

from apps.accounts.models import User


class CareerMateAdminSiteTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            email="admin@example.com",
            password="CareerMateAdmin!2026",
            full_name="CareerMate Admin",
        )
        self.client.force_login(self.admin_user)

    def test_admin_index_lists_careermate_models(self):
        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)
        for model_name in ("Users", "Companies", "Jobs", "Job applications"):
            with self.subTest(model=model_name):
                self.assertContains(response, model_name)

    def test_admin_can_open_custom_user_add_form(self):
        response = self.client.get("/admin/accounts/user/add/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email")
        self.assertContains(response, "Full name")
        self.assertContains(response, "Password")
