
from getpass import getpass

from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import User, Role, UserRole, Admin
from accounts.password_hash import hash_password
from accounts.validators import validate_password_value


class Command(BaseCommand):
    help = "Create the initial Master Admin account."

    def handle(self, *args, **options):
        username = "masteradmin"
        email = "masteradmin@example.com"
        first_name = "soko"
        last_name = "soft"

        if User.objects.filter(username=username).exists():
            raise CommandError("This username already exists.")

        if User.objects.filter(email=email).exists():
            raise CommandError("This email already exists.")

        password = getpass("Enter Master Admin password: ")
        confirm_password = getpass("Confirm password: ")

        if password != confirm_password:
            raise CommandError("Passwords do not match.")

        try:
            validate_password_value(password)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages))

        try:
            password_hash = hash_password(password)
        except ValueError as exc:
            raise CommandError(str(exc))

        try:
            with transaction.atomic():
                role, _ = Role.objects.get_or_create(
                    role_name="Master Admin"
                )

                user = User.objects.create(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    password_hash=password_hash,
                    account_status="Active",
                    created_at=timezone.now(),
                )

                UserRole.objects.create(
                    user_id=user.user_id,
                    role_id=role.role_id,
                )

                Admin.objects.create(
                    user_id=user.user_id,
                    granted_at=timezone.now(),
                )

        except Exception as exc:
            raise CommandError(
                f"Master Admin creation failed: {exc}"
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Master Admin account created successfully."
            )
        )
