
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from marketplace.serializers import ProfileUpdateSerializer


class ProfileUpdateSerializerTests(SimpleTestCase):

    def setUp(self):
        self.user = SimpleNamespace(user_id=12)

    @patch("marketplace.serializers.has_role")
    def test_freelancer_fields_rejected_when_client_is_active(self, has_role_mock):
        has_role_mock.return_value = True

        serializer = ProfileUpdateSerializer(
            data={"headline": "Python Developer"},
            context={
                "user": self.user,
                "active_role": "client",
            },
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("detail", serializer.errors)

    @patch("marketplace.serializers.has_role")
    def test_client_fields_rejected_when_freelancer_is_active(self, has_role_mock):
        has_role_mock.return_value = True

        serializer = ProfileUpdateSerializer(
            data={"company_name": "Example Company"},
            context={
                "user": self.user,
                "active_role": "freelancer",
            },
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("detail", serializer.errors)

    @patch("marketplace.serializers.has_role")
    def test_freelancer_fields_allowed_when_freelancer_is_active(self, has_role_mock):
        has_role_mock.return_value = True

        serializer = ProfileUpdateSerializer(
            data={"headline": "Python Developer"},
            context={
                "user": self.user,
                "active_role": "freelancer",
            },
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    @patch("marketplace.serializers.has_role")
    def test_client_fields_allowed_when_client_is_active(self, has_role_mock):
        has_role_mock.return_value = True

        serializer = ProfileUpdateSerializer(
            data={"company_name": "Example Company"},
            context={
                "user": self.user,
                "active_role": "client",
            },
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    @patch("marketplace.serializers.has_role")
    def test_freelancer_fields_rejected_without_freelancer_role(self, has_role_mock):
        has_role_mock.return_value = False

        serializer = ProfileUpdateSerializer(
            data={"headline": "Python Developer"},
            context={
                "user": self.user,
                "active_role": "freelancer",
            },
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("detail", serializer.errors)

    @patch("marketplace.serializers.has_role")
    def test_client_fields_rejected_without_client_role(self, has_role_mock):
        has_role_mock.return_value = False

        serializer = ProfileUpdateSerializer(
            data={"company_name": "Example Company"},
            context={
                "user": self.user,
                "active_role": "client",
            },
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("detail", serializer.errors)
