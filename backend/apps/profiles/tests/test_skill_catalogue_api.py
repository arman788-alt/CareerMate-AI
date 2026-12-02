from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.profiles.models import Skill


class SkillCatalogueApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = "/api/v1/skills/"

    def test_anyone_can_list_normalized_skill_names(self):
        Skill.objects.create(name="  Python  ")
        Skill.objects.create(name="Django")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(
            [skill["name"] for skill in response.data["results"]],
            ["Django", "Python"],
        )
        self.assertEqual(set(response.data["results"][0]), {"id", "name"})

    def test_search_is_case_insensitive(self):
        Skill.objects.create(name="Python")
        Skill.objects.create(name="PyTorch")
        Skill.objects.create(name="Django")

        response = self.client.get(self.url, {"search": "py"})

        names = {skill["name"] for skill in response.data["results"]}
        self.assertEqual(names, {"Python", "PyTorch"})

    def test_ordering_can_be_reversed(self):
        Skill.objects.create(name="Django")
        Skill.objects.create(name="Python")

        response = self.client.get(self.url, {"ordering": "-name"})

        names = [skill["name"] for skill in response.data["results"]]
        self.assertEqual(names, ["Python", "Django"])

    def test_page_size_is_bounded(self):
        for number in range(5):
            Skill.objects.create(name=f"Skill {number}")

        response = self.client.get(self.url, {"page_size": 2})
        oversized = self.client.get(self.url, {"page_size": 5000})

        self.assertEqual(len(response.data["results"]), 2)
        self.assertEqual(oversized.status_code, status.HTTP_200_OK)
        self.assertEqual(len(oversized.data["results"]), 5)

    def test_catalogue_is_read_only(self):
        response = self.client.post(self.url, {"name": "Go"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(Skill.objects.filter(name="Go").exists())
