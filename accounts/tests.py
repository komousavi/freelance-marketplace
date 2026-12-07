from django.test import SimpleTestCase
from django.core.cache import cache
from django.contrib.sessions.middleware import SessionMiddleware

from rest_framework.test import APIRequestFactory
from rest_framework import status

from accounts.serializers import RegisterSerializer
from accounts.password_hash import hash_password, verify_password
from accounts.views import LoginView


class RegisterSerializerTests(SimpleTestCase):

    def get_valid_data(self):
        return {
            "first_name": "Sara",
            "last_name": "Ahmadi",
            "username": "Sara123",
            "email": "SARA@example.com",
            "phonenumber": "09123456789",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "role": "CLIENT"
        }

    def test_valid_registration_data(self):
        serializer = RegisterSerializer(
            data=self.get_valid_data()
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        self.assertEqual(
            serializer.validated_data["role"],
            "client"
        )

        self.assertEqual(
            serializer.validated_data["email"],
            "sara@example.com"
        )

    def test_username_is_normalized_to_lowercase(self):
        serializer = RegisterSerializer(data=self.get_valid_data())
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["username"], "sara123")

    def test_passwords_must_match(self):
        data = self.get_valid_data()
        data["confirm_password"] = "DifferentPass!123"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("confirm_password", serializer.errors)

    def test_invalid_username(self):
        data = self.get_valid_data()
        data["username"] = "Sara_123"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("username", serializer.errors)

    def test_invalid_role(self):
        data = self.get_valid_data()
        data["role"] = "manager"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("role", serializer.errors)

    def test_password_whitespace_is_preserved(self):
        data = self.get_valid_data()
        data["password"] = " StrongPass!123 "
        data["confirm_password"] = " StrongPass!123 "

        serializer = RegisterSerializer(data=data)

        self.assertTrue(serializer.is_valid(), serializer.errors)

        self.assertEqual(
            serializer.validated_data["password"],
            " StrongPass!123 "
        )
        
        def test_password_over_72_bytes_is_rejected(self):
            data = self.get_valid_data()
            data["password"] = "Aa1!" + ("x" * 69)
            data["confirm_password"] = data["password"]

            serializer = RegisterSerializer(data=data)

            self.assertFalse(serializer.is_valid())
            self.assertIn("password", serializer.errors)


class PasswordHashTests(SimpleTestCase):

    def test_password_hash_and_verify(self):
        user_password = "StrongPass!123"

        saved_password_hash = hash_password(user_password)

        self.assertTrue(
            verify_password(user_password, saved_password_hash)
        )

    def test_wrong_password_fails(self):
        saved_password_hash = hash_password("StrongPass!123")

        self.assertFalse(
            verify_password("WrongPass!123", saved_password_hash)
        )

    def test_invalid_hash_returns_false(self):
        self.assertFalse(
            verify_password("StrongPass!123", "invalid-hash")
        )
        
        def test_hash_rejects_password_over_72_bytes(self):
            user_password = "Aa1!" + ("x" * 69)

            with self.assertRaises(ValueError):
                hash_password(user_password)


class LoginViewTests(SimpleTestCase):

    def setUp(self):
        self.factory = APIRequestFactory()
        cache.clear()

    def tearDown(self):
        cache.clear()

    def send_login_request(self, username, password):
        request = self.factory.post(
            "/accounts/login/",
            {
                "username": username,
                "password": password
            },
            format="json"
        )

        middleware = SessionMiddleware(lambda request: None)
        middleware.process_request(request)

        view = LoginView.as_view()

        return view(request)

    def test_successful_login(self):
        saved_password_hash = hash_password("StrongPass!123")

        user = (
            1,
            "Sara123",
            "sara@example.com",
            saved_password_hash,
            "Active"
        )

        with self.settings(
            CACHES={
                "default": {
                    "BACKEND": (
                        "django.core.cache.backends.locmem.LocMemCache"
                    )
                }
            }
        ):
            from unittest.mock import patch

            with patch.object(
                LoginView,
                "get_user",
                return_value=user
            ):
                response = self.send_login_request(
                    "Sara123",
                    "StrongPass!123"
                )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "Sara123")

    def test_login_with_wrong_password(self):
        saved_password_hash = hash_password("StrongPass!123")

        user = (
            1,
            "Sara123",
            "sara@example.com",
            saved_password_hash,
            "Active"
        )

        from unittest.mock import patch

        with patch.object(
            LoginView,
            "get_user",
            return_value=user
        ):
            response = self.send_login_request(
                "Sara123",
                "WrongPass!123"
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_login_lock_after_five_failed_attempts(self):
        saved_password_hash = hash_password("StrongPass!123")

        user = (
            1,
            "Sara123",
            "sara@example.com",
            saved_password_hash,
            "Active"
        )

        from unittest.mock import patch

        with patch.object(
            LoginView,
            "get_user",
            return_value=user
        ):
            for attempt in range(5):
                response = self.send_login_request(
                    "Sara123",
                    "WrongPass!123"
                )

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS
        )

    def test_username_case_does_not_reset_attempts(self):

        from unittest.mock import patch

        with patch.object(
            LoginView,
            "get_user",
            return_value=None
        ):
            for username in ["Sara123", "sara123", "SARA123", "Sara123"]:
                response = self.send_login_request(
                    username,
                    "WrongPass!123"
                )

            response = self.send_login_request(
                "SARA123",
                "WrongPass!123"
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS
        )

    def test_empty_username_is_rejected(self):
        response = self.send_login_request(
            "   ",
            "StrongPass!123"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )


from django.core.exceptions import ValidationError
from accounts.validators import (
    validate_username,
    validate_role,
    validate_skills,
)


class ValidatorTests(SimpleTestCase):
    def test_username_accepts_english_letters_and_digits(self):
        validate_username("Sara123")

    def test_username_rejects_underscore(self):
        with self.assertRaises(ValidationError):
            validate_username("Sara_123")

    def test_username_rejects_non_english_characters(self):
        with self.assertRaises(ValidationError):
            validate_username("سارا123")

    def test_role_is_case_insensitive(self):
        validate_role("FREELANCER")
        validate_role("Client")

    def test_role_rejects_unknown_value(self):
        with self.assertRaises(ValidationError):
            validate_role("admin")

    def test_skills_accepts_list_with_at_most_15_items(self):
        validate_skills(list(range(1, 16)))

    def test_skills_rejects_more_than_15_items(self):
        with self.assertRaises(ValidationError):
            validate_skills(list(range(1, 17)))

    def test_skills_rejects_non_list_value(self):
        with self.assertRaises(ValidationError):
            validate_skills("1,2,3")
