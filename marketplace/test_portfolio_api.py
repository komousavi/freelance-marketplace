from contextlib import contextmanager
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User, FreelancerProfile, ClientProfile
from marketplace.models import PortfolioItem


class PortfolioAPITests(TestCase):

    @classmethod
    def setUpClass(cls):
        """
        چون مدل PortfolioItem دارای managed=False است،
        جدول آن به‌صورت خودکار در دیتابیس تست ساخته نمی‌شود.

        بنابراین جدول را فقط در دیتابیس تست ایجاد می‌کنیم.
        """
        cls.portfolio_table_created_by_test = False

        table_name = PortfolioItem._meta.db_table

        existing_tables = connection.introspection.table_names()

        if table_name not in existing_tables:
            with connection.schema_editor() as schema_editor:
                schema_editor.create_model(PortfolioItem)

            cls.portfolio_table_created_by_test = True

        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        """
        اگر جدول را خودمان ایجاد کرده باشیم،
        پس از پایان تست‌ها آن را حذف می‌کنیم.
        """
        super().tearDownClass()

        if cls.portfolio_table_created_by_test:
            with connection.schema_editor() as schema_editor:
                schema_editor.delete_model(PortfolioItem)

    def setUp(self):
        self.api = APIClient()

        self.admin_permission_patch = patch(
            "accounts.permissions.is_admin_user",
            return_value=False,
        )
        self.admin_permission_patch.start()
        self.addCleanup(self.admin_permission_patch.stop)

        self.freelancer_user = self.create_user("freelancer")
        self.other_freelancer_user = self.create_user("otherfreelancer")
        self.client_user = self.create_user("client")
        self.outsider_user = self.create_user("outsider")

        self.freelancer_profile = FreelancerProfile.objects.create(
            user=self.freelancer_user,
            certificates="Python Certificate",
            bio="Backend developer",
            location="Test City",
            education="Computer Engineering",
            headline="Django Developer",
        )

        self.other_freelancer_profile = FreelancerProfile.objects.create(
            user=self.other_freelancer_user,
            certificates="Java Certificate",
            bio="Java developer",
            location="Other City",
            education="Computer Engineering",
            headline="Java Developer",
        )

        self.client_profile = ClientProfile.objects.create(
            user=self.client_user,
            company_name="Test Company",
            description="Test client",
        )

        self.portfolio_item = PortfolioItem.objects.create(
            freelancer=self.freelancer_profile,
            title="Digital Library",
            description="A Django-based digital library.",
            project_url="https://github.com/example/library",
            image_url="https://example.com/library.png",
        )

        self.other_portfolio_item = PortfolioItem.objects.create(
            freelancer=self.other_freelancer_profile,
            title="Java Application",
            description="A Java application.",
            project_url="https://github.com/example/java",
            image_url="https://example.com/java.png",
        )

        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    def create_user(self, username):
        return User.objects.create(
            username=username,
            email=f"{username}@example.com",
            phonenumber=None,
            password_hash="test-password-hash",
            created_at=timezone.now(),
            account_status="Active",
            first_name=username.title(),
            last_name="Test",
        )

    def authenticate(self, user):
        self.api.force_authenticate(user=user)

    def set_active_role(self, role):
        session = self.api.session
        session["marketplace_active_role"] = role
        session.save()

    @contextmanager
    def mock_role(self, active_role):
        def role_check(user, role_name):
            return role_name.lower() == (
                active_role.lower() if active_role else None
            )

        with patch(
            "accounts.permissions.has_role",
            side_effect=role_check,
        ):
            yield

    def list_url(self, freelancer_id=None):
        if freelancer_id is None:
            freelancer_id = self.freelancer_profile.freelancer_id

        return reverse(
            "freelancer-portfolio-list",
            kwargs={"freelancer_id": freelancer_id},
        )

    def detail_url(self, portfolio_id=None):
        if portfolio_id is None:
            portfolio_id = self.portfolio_item.portfolio_id

        return reverse(
            "portfolio-item-detail",
            kwargs={"portfolio_id": portfolio_id},
        )

    # =========================================================
    # LIST TESTS
    # =========================================================

    def test_freelancer_can_view_own_portfolio(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.get(self.list_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["title"],
            "Digital Library",
        )

    def test_client_can_view_freelancer_portfolio(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        with self.mock_role("Client"):
            response = self.api.get(self.list_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["title"],
            "Digital Library",
        )

    def test_freelancer_can_view_another_freelancer_portfolio(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.get(
                self.list_url(
                    self.other_freelancer_profile.freelancer_id,
                ),
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["title"],
            "Java Application",
        )

    def test_outsider_cannot_view_portfolio(self):
        self.authenticate(self.outsider_user)
        self.set_active_role("freelancer")

        with self.mock_role(None):
            response = self.api.get(self.list_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # =========================================================
    # CREATE TESTS
    # =========================================================

    def test_freelancer_can_create_portfolio_item(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "title": "New Backend Project",
            "description": "A REST API built with Django.",
            "project_url": "https://github.com/example/backend",
            "image_url": "https://example.com/backend.png",
        }

        with self.mock_role("Freelancer"):
            response = self.api.post(
                reverse("portfolio-create"),
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["title"],
            "New Backend Project",
        )

        self.assertEqual(
            response.data["freelancer_id"],
            self.freelancer_profile.freelancer_id,
        )

        self.assertTrue(
            PortfolioItem.objects.filter(
                freelancer=self.freelancer_profile,
                title="New Backend Project",
            ).exists()
        )

    def test_client_cannot_create_portfolio_item(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        payload = {
            "title": "Unauthorized Project",
        }

        with self.mock_role("Client"):
            response = self.api.post(
                reverse("portfolio-create"),
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_outsider_cannot_create_portfolio_item(self):
        self.authenticate(self.outsider_user)
        self.set_active_role("freelancer")

        with self.mock_role(None):
            response = self.api.post(
                reverse("portfolio-create"),
                {"title": "Unauthorized Project"},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_freelancer_cannot_create_item_without_title(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.post(
                reverse("portfolio-create"),
                {
                    "description": "Project without title",
                },
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_freelancer_cannot_create_item_with_invalid_project_url(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.post(
                reverse("portfolio-create"),
                {
                    "title": "Invalid URL Project",
                    "project_url": "not-a-valid-url",
                },
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # =========================================================
    # DETAIL TESTS
    # =========================================================

    def test_freelancer_can_view_portfolio_item_detail(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.get(self.detail_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["portfolio_id"],
            self.portfolio_item.portfolio_id,
        )

        self.assertEqual(
            response.data["title"],
            "Digital Library",
        )

    def test_client_can_view_portfolio_item_detail(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        with self.mock_role("Client"):
            response = self.api.get(self.detail_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # =========================================================
    # UPDATE TESTS
    # =========================================================

    def test_owner_can_update_portfolio_item(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "title": "Updated Digital Library",
            "description": "Updated project description.",
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.detail_url(),
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.portfolio_item.refresh_from_db()

        self.assertEqual(
            self.portfolio_item.title,
            "Updated Digital Library",
        )

        self.assertEqual(
            self.portfolio_item.description,
            "Updated project description.",
        )

    def test_freelancer_cannot_update_another_users_item(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.detail_url(
                    self.other_portfolio_item.portfolio_id,
                ),
                {
                    "title": "Unauthorized Update",
                },
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.other_portfolio_item.refresh_from_db()

        self.assertEqual(
            self.other_portfolio_item.title,
            "Java Application",
        )

    def test_client_cannot_update_portfolio_item(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        with self.mock_role("Client"):
            response = self.api.patch(
                self.detail_url(),
                {
                    "title": "Unauthorized Update",
                },
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # =========================================================
    # DELETE TESTS
    # =========================================================

    def test_owner_can_delete_portfolio_item(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        portfolio_id = self.portfolio_item.portfolio_id

        with self.mock_role("Freelancer"):
            response = self.api.delete(
                self.detail_url(portfolio_id),
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            PortfolioItem.objects.filter(
                portfolio_id=portfolio_id,
            ).exists()
        )

    def test_freelancer_cannot_delete_another_users_item(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.delete(
                self.detail_url(
                    self.other_portfolio_item.portfolio_id,
                ),
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertTrue(
            PortfolioItem.objects.filter(
                portfolio_id=self.other_portfolio_item.portfolio_id,
            ).exists()
        )

    def test_client_cannot_delete_portfolio_item(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        with self.mock_role("Client"):
            response = self.api.delete(self.detail_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
