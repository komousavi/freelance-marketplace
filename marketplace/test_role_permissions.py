
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from accounts.permissions import (
    IsClient,
    IsFreelancer,
    IsNotAdmin,
    IsMarketplaceAuthenticated,
)


class MarketplaceRolePermissionTests(SimpleTestCase):
    def setUp(self):
        self.request = SimpleNamespace(
            user=SimpleNamespace(user_id=12),
            session={},
        )
        self.view = SimpleNamespace()

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_client_permission_allows_active_client_role(self, filter_mock):
        filter_mock.return_value.exists.return_value = True
        self.request.session["marketplace_active_role"] = "client"

        self.assertTrue(
            IsClient().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_client_permission_denies_when_freelancer_is_active(self, filter_mock):
        filter_mock.return_value.exists.return_value = True
        self.request.session["marketplace_active_role"] = "freelancer"

        self.assertFalse(
            IsClient().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_freelancer_permission_allows_active_freelancer_role(self, filter_mock):
        filter_mock.return_value.exists.return_value = True
        self.request.session["marketplace_active_role"] = "freelancer"

        self.assertTrue(
            IsFreelancer().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_freelancer_permission_denies_when_client_is_active(self, filter_mock):
        filter_mock.return_value.exists.return_value = True
        self.request.session["marketplace_active_role"] = "client"

        self.assertFalse(
            IsFreelancer().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_admin_is_blocked_from_marketplace(self, filter_mock):
        filter_mock.return_value.exists.return_value = True

        self.assertFalse(
            IsNotAdmin().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_legacy_single_client_role_without_session_is_allowed(self, filter_mock):
        filter_mock.return_value.exists.side_effect = [True, True, False]

        self.assertTrue(
            IsClient().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_legacy_dual_role_without_session_is_denied(self, filter_mock):
        filter_mock.return_value.exists.side_effect = [True, True, True]

        self.assertFalse(
            IsClient().has_permission(self.request, self.view)
        )

    def test_anonymous_user_is_not_authenticated(self):
        self.request.user = SimpleNamespace()

        self.assertFalse(
            IsMarketplaceAuthenticated().has_permission(
                self.request,
                self.view,
            )
        )
