
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.db import IntegrityError, connection
from django.test import TestCase, TransactionTestCase

from rest_framework.test import APIRequestFactory
from rest_framework import status

from accounts.models import Role
from accounts.serializers import RegisterSerializer
from accounts.views import RegisterView
from accounts.password_hash import verify_password


class RegisterSerializerTests(TestCase):

    def get_valid_data(self):
        return {
            "first_name": "Sara",
            "last_name": "Ahmadi",
            "username": "Sara123",
            "email": "SARA@example.com",
            "phonenumber": "09123456789",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "role": "client",
        }

    def test_serializer_accepts_valid_data(self):
        serializer = RegisterSerializer(data=self.get_valid_data())

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_serializer_normalizes_username_and_email(self):
        serializer = RegisterSerializer(data=self.get_valid_data())

        self.assertTrue(serializer.is_valid(), serializer.errors)

        self.assertEqual(
            serializer.validated_data["username"],
            "sara123"
        )

        self.assertEqual(
            serializer.validated_data["email"],
            "sara@example.com"
        )

    def test_serializer_normalizes_role(self):
        data = self.get_valid_data()
        data["role"] = "FREELANCER"

        serializer = RegisterSerializer(data=data)

        self.assertTrue(serializer.is_valid(), serializer.errors)

        self.assertEqual(
            serializer.validated_data["role"],
            "freelancer"
        )

    def test_serializer_rejects_invalid_username(self):
        data = self.get_valid_data()
        data["username"] = "sara_123"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("username", serializer.errors)

    def test_serializer_rejects_invalid_email(self):
        data = self.get_valid_data()
        data["email"] = "invalid-email"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

    def test_serializer_accepts_both_marketplace_roles(self):
        data = self.get_valid_data()
        data["role"] = "both"
        serializer = RegisterSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["role"], "both")

    def test_serializer_rejects_invalid_role(self):
        data = self.get_valid_data()
        data["role"] = "admin"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("role", serializer.errors)

    def test_serializer_rejects_mismatched_passwords(self):
        data = self.get_valid_data()
        data["confirm_password"] = "AnotherPass123!"

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("confirm_password", serializer.errors)

    def test_serializer_rejects_password_over_72_bytes(self):
        data = self.get_valid_data()
        data["password"] = "A" * 73
        data["confirm_password"] = "A" * 73

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("password", serializer.errors)

    def test_serializer_allows_optional_phone_number(self):
        data = self.get_valid_data()
        data.pop("phonenumber")
        serializer = RegisterSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["phonenumber"], "")

    def test_serializer_rejects_missing_required_fields(self):
        data = self.get_valid_data()
        del data["first_name"]
        del data["email"]

        serializer = RegisterSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("first_name", serializer.errors)
        self.assertIn("email", serializer.errors)


class RegisterAPITests(TestCase):

    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = RegisterView.as_view()

    def get_valid_data(self):
        return {
            "first_name": "Sara",
            "last_name": "Ahmadi",
            "username": "Sara123",
            "email": "sara@example.com",
            "phonenumber": "09123456789",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "role": "client",
        }

    def post_register(self, data=None):
        if data is None:
            data = self.get_valid_data()

        request = self.factory.post(
            "/accounts/register/",
            data,
            format="json"
        )

        return self.view(request)

    @contextmanager
    def registration_mocks(self, role_name="Client"):
        with (
            patch("accounts.views.User.objects.filter") as user_filter,
            patch("accounts.views.User.objects.create") as user_create,
            patch("accounts.views.Role.objects.get") as role_get,
            patch("accounts.views.ClientProfile.objects.create") as client_create,
            patch("accounts.views.FreelancerProfile.objects.create") as freelancer_create,
            patch("accounts.views.connection.cursor") as cursor_mock,
        ):
            user_filter.return_value.exists.side_effect = [False, False]

            role_get.return_value = SimpleNamespace(
                role_id=2,
                role_name=role_name
            )

            user_create.return_value = SimpleNamespace(
                user_id=42,
                username="sara123",
                email="sara@example.com"
            )

            cursor_context = MagicMock()
            cursor_mock.return_value = cursor_context

            yield {
                "user_filter": user_filter,
                "user_create": user_create,
                "role_get": role_get,
                "client_create": client_create,
                "freelancer_create": freelancer_create,
                "cursor": cursor_context.__enter__.return_value,
            }

    def test_register_succeeds_for_client(self):
        with self.registration_mocks() as mocks:
            response = self.post_register()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(
            response.data["detail"],
            "ثبت‌نام با موفقیت انجام شد."
        )

        self.assertEqual(response.data["user"]["user_id"], 42)
        self.assertEqual(response.data["user"]["role"], "Client")

        mocks["client_create"].assert_called_once()
        mocks["freelancer_create"].assert_not_called()

    def test_register_succeeds_for_freelancer(self):
        data = self.get_valid_data()
        data["role"] = "freelancer"

        with self.registration_mocks(role_name="Freelancer") as mocks:
            response = self.post_register(data)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        mocks["freelancer_create"].assert_called_once()
        mocks["client_create"].assert_not_called()

    def test_register_creates_both_profiles_for_dual_role_account(self):
        data = self.get_valid_data()
        data["role"] = "both"
        with self.registration_mocks() as mocks:
            response = self.post_register(data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["role"], "both")
        self.assertEqual(len(response.data["user"]["roles"]), 2)
        mocks["client_create"].assert_called_once()
        mocks["freelancer_create"].assert_called_once()
        insert_calls = [
            call
            for call in mocks["cursor"].execute.call_args_list
            if "INSERT INTO user_roles" in call.args[0]
        ]

        self.assertEqual(len(insert_calls), 2)

    def test_register_hashes_password_before_saving(self):
        with self.registration_mocks() as mocks:
            self.post_register()

        saved_password_hash = (
            mocks["user_create"].call_args.kwargs["password_hash"]
        )

        self.assertNotEqual(
            saved_password_hash,
            "StrongPass123!"
        )

        self.assertTrue(
            verify_password(
                "StrongPass123!",
                saved_password_hash
            )
        )

    def test_register_normalizes_username_and_email_before_saving(self):
        data = self.get_valid_data()
        data["username"] = "Sara123"
        data["email"] = "SARA@EXAMPLE.COM"

        with self.registration_mocks() as mocks:
            response = self.post_register(data)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        create_data = mocks["user_create"].call_args.kwargs

        self.assertEqual(create_data["username"], "sara123")
        self.assertEqual(create_data["email"], "sara@example.com")

    def test_register_assigns_role_to_user(self):
        with self.registration_mocks() as mocks:
            self.post_register()

        execute_calls = mocks["cursor"].execute.call_args_list

        insert_calls = [
            call
            for call in execute_calls
            if call.args and "INSERT INTO user_roles" in call.args[0]
        ]

        self.assertEqual(len(insert_calls), 1)

        query, params = insert_calls[0].args

        self.assertIn("INSERT INTO user_roles", query)
        self.assertEqual(params, [42, 2])

    def test_register_rejects_duplicate_username(self):
        with self.registration_mocks() as mocks:
            mocks["user_filter"].return_value.exists.side_effect = [
                True
            ]

            response = self.post_register()

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertIn("username", response.data)
        mocks["user_create"].assert_not_called()

    def test_register_rejects_duplicate_email(self):
        with self.registration_mocks() as mocks:
            mocks["user_filter"].return_value.exists.side_effect = [
                False,
                True
            ]

            response = self.post_register()

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertIn("email", response.data)
        mocks["user_create"].assert_not_called()

    def test_register_rejects_role_not_found(self):
        with self.registration_mocks() as mocks:
            mocks["role_get"].side_effect = Role.DoesNotExist

            response = self.post_register()

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertIn("role", response.data)
        mocks["user_create"].assert_not_called()

    def test_register_rejects_admin_role(self):
        data = self.get_valid_data()
        data["role"] = "admin"

        response = self.post_register(data)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_register_rejects_invalid_data_without_database_operations(self):
        data = self.get_valid_data()
        data["username"] = "invalid_username"

        with self.registration_mocks() as mocks:
            response = self.post_register(data)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        mocks["user_filter"].assert_not_called()
        mocks["user_create"].assert_not_called()

    def test_register_handles_database_integrity_error(self):
        with self.registration_mocks() as mocks:
            mocks["user_create"].side_effect = IntegrityError

            response = self.post_register()

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertIn("detail", response.data)


class RegisterTransactionTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = RegisterView.as_view()

        with connection.cursor() as cursor:

            cursor.execute("""
                CREATE TEMPORARY TABLE users (
                    user_id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    phonenumber VARCHAR(20),
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    account_status VARCHAR(20) NOT NULL,
                    first_name VARCHAR(100) NOT NULL,
                    last_name VARCHAR(100) NOT NULL,
                    last_updated_at TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TEMPORARY TABLE roles (
                    role_id SERIAL PRIMARY KEY,
                    role_name VARCHAR(30) UNIQUE NOT NULL
                )
            """)

            cursor.execute("""
                CREATE TEMPORARY TABLE user_roles (
                    user_id INTEGER NOT NULL REFERENCES users(user_id),
                    role_id INTEGER NOT NULL REFERENCES roles(role_id),
                    PRIMARY KEY (user_id, role_id)
                )
            """)

            cursor.execute("""
                INSERT INTO roles (role_name)
                VALUES ('Client')
            """)

    def tearDown(self):
        with connection.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS user_roles")
            cursor.execute("DROP TABLE IF EXISTS users")
            cursor.execute("DROP TABLE IF EXISTS roles")

        super().tearDown()

    def test_register_rolls_back_user_and_role_when_profile_creation_fails(self):

        request_data = {
            "first_name": "Sara",
            "last_name": "Ahmadi",
            "username": "Sara123",
            "email": "sara@example.com",
            "phonenumber": "09123456789",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "role": "client",
        }

        request = self.factory.post(
            "/accounts/register/",
            request_data,
            format="json"
        )

        with patch(
            "accounts.views.ClientProfile.objects.create",
            side_effect=IntegrityError("Simulated profile creation failure")
        ) as profile_create:

            response = self.view(request)

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        profile_create.assert_called_once()

        with connection.cursor() as cursor:

            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM user_roles")
            user_role_count = cursor.fetchone()[0]

        self.assertEqual(
            user_count,
            0,
            "User should be rolled back after profile creation failure."
        )

        self.assertEqual(
            user_role_count,
            0,
            "User role should be rolled back after profile creation failure."
        )
