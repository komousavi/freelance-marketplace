
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, ClientProfile
from marketplace.models import Project


class ProjectAutocompleteTests(TestCase):

    def setUp(self):
        self.client_api = APIClient()
        self.url = reverse("project-autocomplete")

        self.user = User.objects.create(
            username="autocomplete_client",
            email="autocomplete@example.com",
            password_hash="test_hash",
            account_status="Active",
            first_name="Test",
            last_name="Client",
            created_at=timezone.now(),
        )

        self.client_profile = ClientProfile.objects.create(
            user=self.user,
            company_name="Test Company",
        )

    def create_project(self, title, description, status):
        return Project.objects.create(
            client=self.client_profile,
            title=title,
            description=description,
            status=status,
            pricing_type=Project.PricingType.FIXED,
            created_at=timezone.now(),
        )

    def test_search_by_title(self):
        self.create_project(
            "Python Developer",
            "Build a backend application",
            Project.Status.OPEN,
        )

        response = self.client_api.get(
            self.url,
            {"search": "Python"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["title"],
            "Python Developer",
        )

    def test_search_by_description(self):
        self.create_project(
            "Backend Developer",
            "Develop an application using Django",
            Project.Status.OPEN,
        )

        response = self.client_api.get(
            self.url,
            {"search": "Django"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_short_search_returns_empty_results(self):
        response = self.client_api.get(
            self.url,
            {"search": "P"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])

    def test_non_open_projects_are_excluded(self):
        self.create_project(
            "Python Developer",
            "Build a backend application",
            Project.Status.SUBMITTED,
        )

        response = self.client_api.get(
            self.url,
            {"search": "Python"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])

    def test_results_are_limited_to_ten(self):
        for i in range(12):
            self.create_project(
                f"Python Project {i}",
                "Backend development",
                Project.Status.OPEN,
            )

        response = self.client_api.get(
            self.url,
            {"search": "Python"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 10)
