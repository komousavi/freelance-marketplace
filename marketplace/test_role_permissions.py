from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from accounts.permissions import IsClient, IsFreelancer, IsNotAdmin


class MarketplaceRolePermissionTests(SimpleTestCase):
    def setUp(self):
        self.request = SimpleNamespace(
            user=SimpleNamespace(user_id=12)
        )
        self.view = SimpleNamespace()

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_client_permission_allows_client_role(self, filter_mock):
        filter_mock.return_value.exists.return_value = True

        self.assertTrue(
            IsClient().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_freelancer_permission_uses_freelancer_role(self, filter_mock):
        filter_mock.return_value.exists.return_value = False

        self.assertFalse(
            IsFreelancer().has_permission(self.request, self.view)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_admin_is_blocked_from_marketplace(self, filter_mock):
        filter_mock.return_value.exists.return_value = True

        self.assertFalse(
            IsNotAdmin().has_permission(self.request, self.view)
        )

    def test_anonymous_user_is_not_authenticated(self):
        self.request.user = SimpleNamespace()

        from accounts.permissions import IsMarketplaceAuthenticated

        self.assertFalse(
            IsMarketplaceAuthenticated().has_permission(self.request, self.view)
        )
