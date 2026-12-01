
import hashlib

from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase

from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import User


class SessionLoginAPITests(TestCase):

    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)

    def tearDown(self):
        cache.clear()

    def make_user(self):
        return SimpleNamespace(
            user_id=42,
            username="Sara123",
            email="sara@example.com",
            first_name="Sara",
            last_name="Ahmadi",
            account_status="Active",
            password_hash="stored-hash",
        )

    def set_authenticated_session(self, user):
        session = self.client.session
        session["marketplace_user_id"] = user.user_id
        session["marketplace_password_version"] = hashlib.sha256(
            user.password_hash.encode("utf-8")
        ).hexdigest()
        session.save()

    def get_csrf_token(self):
        response = self.client.get("/accounts/csrf/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertIn("csrfToken", response.data)
        self.assertIn(
            settings.CSRF_COOKIE_NAME,
            self.client.cookies,
        )

        return response.data["csrfToken"]

    def post_with_csrf(self, url, data=None):
        csrf_token = self.get_csrf_token()

        return self.client.post(
            url,
            data or {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

    # Login tests

    @patch("accounts.session_views._user_roles", return_value=["Client"])
    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_routed_login_succeeds_with_username(
        self,
        filter_mock,
        verify_mock,
        roles_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        response = self.post_with_csrf(
            "/accounts/login/",
            {
                "username": "Sara123",
                "password": "StrongPass!123",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data["user"]["username"],
            "Sara123",
        )
        self.assertEqual(
            self.client.session["marketplace_user_id"],
            42,
        )

        expected_version = hashlib.sha256(
            user.password_hash.encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            self.client.session["marketplace_password_version"],
            expected_version,
        )

    @patch("accounts.session_views.verify_password", return_value=False)
    @patch("accounts.session_views.User.objects.filter")
    def test_routed_login_rejects_wrong_password(
        self,
        filter_mock,
        verify_mock,
    ):
        filter_mock.return_value.first.return_value = self.make_user()

        response = self.post_with_csrf(
            "/accounts/login/",
            {
                "username": "Sara123",
                "password": "WrongPass!123",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertEqual(
            response.data["detail"],
            "Invalid username or password.",
        )

    def test_routed_login_requires_username_not_email(self):
        response = self.post_with_csrf(
            "/accounts/login/",
            {
                "email": "sara@example.com",
                "password": "StrongPass!123",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_routed_login_rejects_request_without_csrf(self):
        response = self.client.post(
            "/accounts/login/",
            {
                "username": "Sara123",
                "password": "StrongPass!123",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    @patch("accounts.session_views.User.objects.filter")
    def test_routed_login_locks_after_five_failed_attempts(
        self,
        filter_mock,
    ):
        filter_mock.return_value.first.return_value = None

        for _ in range(4):
            response = self.post_with_csrf(
                "/accounts/login/",
                {
                    "username": "Unknown123",
                    "password": "WrongPass!123",
                },
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_401_UNAUTHORIZED,
            )

        response = self.post_with_csrf(
            "/accounts/login/",
            {
                "username": "Unknown123",
                "password": "WrongPass!123",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # Logout tests

    def test_logout_rejects_request_without_authenticated_session(self):
        response = self.client.post(
            "/accounts/logout/",
            {},
            format="json",
        )

        self.assertIn(
            response.status_code,
            (
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ),
        )

    @patch("accounts.session_views.User.objects.get")
    def test_logout_rejects_authenticated_session_without_csrf(
        self,
        get_mock,
    ):
        user = self.make_user()
        get_mock.return_value = user

        self.set_authenticated_session(user)

        response = self.client.post(
            "/accounts/logout/",
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    @patch("accounts.session_views.User.objects.get")
    def test_logout_succeeds_with_valid_session_and_csrf(
        self,
        get_mock,
    ):
        user = self.make_user()
        get_mock.return_value = user

        self.set_authenticated_session(user)

        response = self.post_with_csrf(
            "/accounts/logout/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn(
            "marketplace_user_id",
            self.client.session,
        )

    @patch("accounts.session_views.User.objects.get")
    def test_inactive_or_deleted_session_user_is_rejected(
        self,
        get_mock,
    ):
        get_mock.side_effect = User.DoesNotExist

        session = self.client.session
        session["marketplace_user_id"] = 42
        session["marketplace_password_version"] = "old-version"
        session.save()

        response = self.post_with_csrf(
            "/accounts/logout/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertNotIn(
            "marketplace_user_id",
            self.client.session,
        )

    @patch("accounts.session_views.User.objects.get")
    def test_old_session_is_rejected_after_password_change(
        self,
        get_mock,
    ):
        user = self.make_user()

        session = self.client.session
        session["marketplace_user_id"] = user.user_id
        session["marketplace_password_version"] = hashlib.sha256(
            "old-password-hash".encode("utf-8")
        ).hexdigest()
        session.save()

        get_mock.return_value = user

        response = self.post_with_csrf(
            "/accounts/logout/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertNotIn(
            "marketplace_user_id",
            self.client.session,
        )
