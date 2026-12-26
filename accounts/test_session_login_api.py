
import hashlib

from types import SimpleNamespace
from unittest.mock import Mock, MagicMock, patch

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase

from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from accounts.password_hash import verify_password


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

    def mock_login_database(self, user, roles, requested_role):
        locked_user_manager = Mock()
        locked_user_manager.filter.return_value.first.return_value = user

        role_name = (
            "Client" if requested_role == "client"
            else "Freelancer"
        )

        role_object = SimpleNamespace(
            role_id=2,
            role_name=role_name,
        )

        role_manager = Mock()
        role_manager.filter.return_value.first.return_value = role_object

        normalized_roles = {name.lower() for name in roles}

        updated_roles = list(roles)

        if requested_role not in normalized_roles:
            updated_roles.append(role_name)

        return {
            "locked_user": patch(
                "accounts.session_views.User.objects.select_for_update",
                return_value=locked_user_manager,
            ),
            "roles": patch(
                "accounts.session_views._user_roles",
                side_effect=[roles, updated_roles],
            ),
            "role": patch(
                "accounts.session_views.Role.objects.filter",
                role_manager.filter,
            ),
            "client_profile": patch(
                "accounts.session_views.ClientProfile.objects.get_or_create"
            ),
            "freelancer_profile": patch(
                "accounts.session_views.FreelancerProfile.objects.get_or_create"
            ),
            "cursor": patch(
                "accounts.session_views.connection.cursor"
            ),
        }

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

    # --------------------------------------------------
    # Login tests
    # --------------------------------------------------

    @patch("accounts.session_views._user_roles", return_value=["Client"])
    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_routed_login_succeeds_with_email(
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
                "email": "sara@example.com",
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

    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_login_with_existing_client_role(
        self,
        filter_mock,
        verify_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        patches = self.mock_login_database(
            user,
            ["Client"],
            "client",
        )

        with (
            patches["locked_user"],
            patches["roles"],
            patches["role"],
            patches["client_profile"] as client_profile_mock,
            patches["freelancer_profile"],
            patches["cursor"],
        ):
            response = self.post_with_csrf(
                "/accounts/login/",
                {
                    "email": "sara@example.com",
                    "password": "StrongPass!123",
                    "role": "client",
                },
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["active_role"], "client")
        self.assertEqual(response.data["user"]["roles"], ["Client"])
        self.assertEqual(
            self.client.session["marketplace_active_role"],
            "client",
        )

        client_profile_mock.assert_called_once_with(
            user_id=user.user_id
        )

    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_login_adds_freelancer_role_to_existing_client(
        self,
        filter_mock,
        verify_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        patches = self.mock_login_database(
            user,
            ["Client"],
            "freelancer",
        )

        with (
            patches["locked_user"],
            patches["roles"],
            patches["role"],
            patches["client_profile"],
            patches["freelancer_profile"] as freelancer_profile_mock,
            patches["cursor"] as cursor_mock,
        ):
            response = self.post_with_csrf(
                "/accounts/login/",
                {
                    "email": "sara@example.com",
                    "password": "StrongPass!123",
                    "role": "freelancer",
                },
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(
            response.data["user"]["roles"],
            ["Client", "Freelancer"],
        )

        self.assertEqual(
            response.data["user"]["active_role"],
            "freelancer",
        )

        self.assertEqual(
            self.client.session["marketplace_active_role"],
            "freelancer",
        )

        freelancer_profile_mock.assert_called_once_with(
            user_id=user.user_id
        )

        cursor_mock.return_value.__enter__.return_value.execute.assert_called_once()

    @patch(
    "accounts.session_views._user_roles",
    return_value=["Client", "Freelancer"],
    )
    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_dual_role_login_requires_role_selection(
        self,
        filter_mock,
        verify_mock,
        roles_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        locked_user_manager = Mock()
        locked_user_manager.filter.return_value.first.return_value = user

        with patch(
            "accounts.session_views.User.objects.select_for_update",
            return_value=locked_user_manager,
        ):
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

        self.assertIn("multiple marketplace roles", response.data["detail"])

    @patch("accounts.session_views._user_roles")
    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_admin_cannot_switch_to_marketplace_role(
        self,
        filter_mock,
        verify_mock,
        roles_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user
        roles_mock.return_value = ["Admin"]

        locked_user_manager = Mock()
        locked_user_manager.filter.return_value.first.return_value = user

        with patch(
            "accounts.session_views.User.objects.select_for_update",
            return_value=locked_user_manager,
        ):
            response = self.post_with_csrf(
                "/accounts/login/",
                {
                    "email": "sara@example.com",
                    "password": "StrongPass!123",
                    "role": "client",
                },
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            response.data["detail"],
            "Admin accounts cannot switch marketplace roles.",
        )

        self.assertNotIn(
            "marketplace_active_role",
            self.client.session,
        )

    @patch(
    "accounts.session_views._user_roles",
    return_value=["Client"],
    )
    @patch("accounts.session_views.verify_password", return_value=True)
    @patch("accounts.session_views.User.objects.filter")
    def test_single_role_login_without_role_selection(
        self,
        filter_mock,
        verify_mock,
        roles_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        locked_user_manager = Mock()
        locked_user_manager.filter.return_value.first.return_value = user

        with patch(
            "accounts.session_views.User.objects.select_for_update",
            return_value=locked_user_manager,
        ):
            response = self.post_with_csrf(
                "/accounts/login/",
                {
                    "email": "sara@example.com",
                    "password": "StrongPass!123",
                },
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["active_role"], "client")
        self.assertEqual(
            self.client.session["marketplace_active_role"],
            "client",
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
                "email": "sara@example.com",
                "password": "WrongPass!123",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            response.data["detail"],
            "Invalid email or password.",
        )

    def test_routed_login_requires_email_not_username(self):
        response = self.post_with_csrf(
            "/accounts/login/",
            {
                "username": "Sara123",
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
                "email": "sara@example.com",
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
                    "email": "unknown@example.com",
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
                "email": "unknown@example.com",
                "password": "WrongPass!123",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # --------------------------------------------------
    # Logout tests
    # --------------------------------------------------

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


class ForgotPasswordAPITests(TestCase):

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def make_user(self):
        return SimpleNamespace(
            user_id=42,
            email="sara@example.com",
            account_status="Active",
        )

    # --------------------------------------------------
    # Forgot password tests
    # --------------------------------------------------

    @patch("accounts.session_views.send_mail")
    @patch("accounts.session_views.User.objects.filter")
    def test_forgot_password_sends_email_for_registered_user(
        self,
        filter_mock,
        send_mail_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        with patch(
            "accounts.session_views.secrets.token_urlsafe",
            return_value="test-token",
        ):
            response = self.client.post(
                "/accounts/forgot-password/",
                {"email": "sara@example.com"},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        send_mail_mock.assert_called_once()

        token_hash = hashlib.sha256(
            "test-token".encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            cache.get(f"password-reset:{token_hash}"),
            user.user_id,
        )
        self.assertEqual(
            cache.get(f"password-reset-user:{user.user_id}"),
            token_hash,
        )

    @patch("accounts.session_views.send_mail")
    @patch("accounts.session_views.User.objects.filter")
    def test_forgot_password_returns_same_response_for_unknown_email(
        self,
        filter_mock,
        send_mail_mock,
    ):
        filter_mock.return_value.first.return_value = None

        response = self.client.post(
            "/accounts/forgot-password/",
            {"email": "unknown@example.com"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data["detail"],
            "If the email is registered, a reset link has been sent.",
        )
        send_mail_mock.assert_not_called()

    def test_forgot_password_rejects_empty_email(self):
        response = self.client.post(
            "/accounts/forgot-password/",
            {"email": ""},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    @patch("accounts.session_views.User.objects.filter")
    def test_forgot_password_does_not_send_email_to_inactive_user(
        self,
        filter_mock,
    ):
        inactive_user = SimpleNamespace(
            user_id=42,
            email="inactive@example.com",
            account_status="Inactive",
        )

        filter_mock.return_value.first.return_value = inactive_user

        with patch("accounts.session_views.send_mail") as send_mail_mock:
            response = self.client.post(
                "/accounts/forgot-password/",
                {"email": "inactive@example.com"},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        send_mail_mock.assert_not_called()

    @patch("accounts.session_views.User.objects.filter")
    def test_forgot_password_rate_limit_by_email(
        self,
        filter_mock,
    ):
        filter_mock.return_value.first.return_value = None

        responses = []

        for _ in range(5):
            response = self.client.post(
                "/accounts/forgot-password/",
                {"email": "unknown@example.com"},
                format="json",
            )
            responses.append(response.status_code)

        self.assertEqual(
            responses[:4],
            [status.HTTP_200_OK] * 4,
        )
        self.assertEqual(
            responses[4],
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    @patch("accounts.session_views.User.objects.filter")
    def test_forgot_password_rate_limit_by_ip(
        self,
        filter_mock,
    ):
        filter_mock.return_value.first.return_value = None

        responses = []

        for index in range(20):
            response = self.client.post(
                "/accounts/forgot-password/",
                {"email": f"user{index}@example.com"},
                format="json",
                REMOTE_ADDR="192.0.2.10",
            )
            responses.append(response.status_code)

        self.assertEqual(
            responses[:19],
            [status.HTTP_200_OK] * 19,
        )
        self.assertEqual(
            responses[19],
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    @patch("accounts.session_views.send_mail")
    @patch("accounts.session_views.User.objects.filter")
    def test_new_reset_link_invalidates_previous_link(
        self,
        filter_mock,
        send_mail_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        with patch(
            "accounts.session_views.secrets.token_urlsafe",
            side_effect=["first-token", "second-token"],
        ):
            first_response = self.client.post(
                "/accounts/forgot-password/",
                {"email": "sara@example.com"},
                format="json",
            )

            first_hash = hashlib.sha256(
                "first-token".encode("utf-8")
            ).hexdigest()

            second_response = self.client.post(
                "/accounts/forgot-password/",
                {"email": "sara@example.com"},
                format="json",
            )

        second_hash = hashlib.sha256(
            "second-token".encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            second_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIsNone(
            cache.get(f"password-reset:{first_hash}")
        )
        self.assertEqual(
            cache.get(f"password-reset:{second_hash}"),
            user.user_id,
        )
        self.assertEqual(
            cache.get(f"password-reset-user:{user.user_id}"),
            second_hash,
        )

        self.assertEqual(
            send_mail_mock.call_count,
            2,
        )

    @patch("accounts.session_views.User.objects.filter")
    def test_forgot_password_handles_email_delivery_failure(
        self,
        filter_mock,
    ):
        user = self.make_user()
        filter_mock.return_value.first.return_value = user

        with patch(
            "accounts.session_views.secrets.token_urlsafe",
            return_value="email-failure-token",
        ):
            with patch(
                "accounts.session_views.send_mail",
                side_effect=RuntimeError("Mail server unavailable"),
            ):
                with self.assertLogs(
                    "accounts.session_views",
                    level="ERROR",
                ):
                    response = self.client.post(
                        "/accounts/forgot-password/",
                        {"email": "sara@example.com"},
                        format="json",
                    )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        token_hash = hashlib.sha256(
            "email-failure-token".encode("utf-8")
        ).hexdigest()

        self.assertIsNone(
            cache.get(f"password-reset:{token_hash}")
        )
        self.assertIsNone(
            cache.get(f"password-reset-user:{user.user_id}")
        )


class ResetPasswordAPITests(TestCase):

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def create_reset_token(self, token, user_id=42):
        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        token_key = f"password-reset:{token_hash}"
        user_token_key = f"password-reset-user:{user_id}"

        cache.set(
            token_key,
            user_id,
            timeout=900,
        )

        cache.set(
            user_token_key,
            token_hash,
            timeout=900,
        )

        return token_hash, token_key, user_token_key

    def make_user(self):
        return SimpleNamespace(
            user_id=42,
            password_hash="old-password-hash",
            last_updated_at=None,
            save=Mock(),
        )

    def valid_reset_data(self, token):
        return {
            "token": token,
            "password": "NewStrongPass!123",
            "confirm_password": "NewStrongPass!123",
        }

    # --------------------------------------------------
    # Successful reset
    # --------------------------------------------------

    @patch("accounts.session_views.User.objects.select_for_update")
    def test_reset_password_succeeds_with_valid_token(
        self,
        select_for_update_mock,
    ):
        user = self.make_user()
        select_for_update_mock.return_value.get.return_value = user

        token = "valid-reset-token"

        token_hash, token_key, user_token_key = (
            self.create_reset_token(token, user.user_id)
        )

        response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data(token),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            verify_password(
                "NewStrongPass!123",
                user.password_hash,
            )
        )

        user.save.assert_called_once_with(
            update_fields=[
                "password_hash",
                "last_updated_at",
            ]
        )

        self.assertIsNotNone(user.last_updated_at)

        self.assertIsNone(cache.get(token_key))
        self.assertIsNone(cache.get(f"{token_key}:used"))
        self.assertIsNone(cache.get(user_token_key))

    # --------------------------------------------------
    # Invalid token cases
    # --------------------------------------------------

    def test_reset_password_rejects_invalid_token(self):
        response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data("invalid-token"),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("token", response.data)

    def test_reset_password_rejects_expired_token(self):
        token = "expired-reset-token"

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        token_key = f"password-reset:{token_hash}"

        cache.set(
            token_key,
            42,
            timeout=0,
        )

        response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data(token),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("token", response.data)

    def test_reset_password_rejects_reused_token(self):
        user = self.make_user()
        token = "used-reset-token"

        self.create_reset_token(token, user.user_id)

        with patch(
            "accounts.session_views.User.objects.select_for_update"
        ) as select_for_update_mock:

            select_for_update_mock.return_value.get.return_value = user

            first_response = self.client.post(
                "/accounts/reset-password/",
                self.valid_reset_data(token),
                format="json",
            )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        second_response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data(token),
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("token", second_response.data)

    def test_reset_password_rejects_token_not_registered_for_user(self):
        token = "stale-reset-token"

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        # Token exists, but it is not the current token
        # registered for this user.
        cache.set(
            f"password-reset:{token_hash}",
            42,
            timeout=900,
        )

        cache.set(
            "password-reset-user:42",
            "another-token-hash",
            timeout=900,
        )

        response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data(token),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("token", response.data)

    def test_reset_password_rejects_when_user_lock_is_held(self):
        token = "locked-reset-token"

        token_hash, token_key, user_token_key = (
            self.create_reset_token(token)
        )

        cache.set(
            "password-reset-user-lock:42",
            True,
            timeout=60,
        )

        response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data(token),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # The request did not acquire the lock,
        # so the original token remains available.
        self.assertEqual(
            cache.get(token_key),
            42,
        )
        self.assertEqual(
            cache.get(user_token_key),
            token_hash,
        )

    # --------------------------------------------------
    # Password validation
    # --------------------------------------------------

    def test_reset_password_rejects_mismatched_passwords(self):
        response = self.client.post(
            "/accounts/reset-password/",
            {
                "token": "some-token",
                "password": "NewStrongPass!123",
                "confirm_password": "DifferentPass!456",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("confirm_password", response.data)

    def test_reset_password_rejects_weak_password(self):
        response = self.client.post(
            "/accounts/reset-password/",
            {
                "token": "some-token",
                "password": "123",
                "confirm_password": "123",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("password", response.data)

    def test_reset_password_rejects_missing_fields(self):
        valid_data = {
            "token": "some-token",
            "password": "NewStrongPass!123",
            "confirm_password": "NewStrongPass!123",
        }

        for missing_field in valid_data:
            data = valid_data.copy()
            del data[missing_field]

            with self.subTest(missing_field=missing_field):
                response = self.client.post(
                    "/accounts/reset-password/",
                    data,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    # --------------------------------------------------
    # User and database failure cases
    # --------------------------------------------------

    @patch("accounts.session_views.User.objects.select_for_update")
    def test_reset_password_rejects_deleted_user(
        self,
        select_for_update_mock,
    ):
        token = "deleted-user-reset-token"

        token_hash, token_key, user_token_key = (
            self.create_reset_token(token)
        )

        select_for_update_mock.return_value.get.side_effect = (
            User.DoesNotExist
        )

        response = self.client.post(
            "/accounts/reset-password/",
            self.valid_reset_data(token),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIsNone(cache.get(token_key))
        self.assertIsNone(cache.get(f"{token_key}:used"))
        self.assertIsNone(cache.get(user_token_key))

    @patch("accounts.session_views.User.objects.select_for_update")
    def test_reset_password_preserves_token_when_database_save_fails(
        self,
        select_for_update_mock,
    ):
        user = self.make_user()

        user.save.side_effect = RuntimeError(
            "Database save failed"
        )

        select_for_update_mock.return_value.get.return_value = user

        token = "database-failure-token"

        token_hash, token_key, user_token_key = (
            self.create_reset_token(token, user.user_id)
        )

        used_key = f"{token_key}:used"

        with self.assertRaises(RuntimeError):
            self.client.post(
                "/accounts/reset-password/",
                self.valid_reset_data(token),
                format="json",
            )

        # Failed database operation must not consume the token.
        self.assertEqual(
            cache.get(token_key),
            user.user_id,
        )
        self.assertEqual(
            cache.get(user_token_key),
            token_hash,
        )
        self.assertIsNone(cache.get(used_key))

        # The temporary lock must be released.
        self.assertIsNone(
            cache.get("password-reset-user-lock:42")
        )
