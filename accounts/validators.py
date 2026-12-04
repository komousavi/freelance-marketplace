
import re

from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password


BCRYPT_MAX_PASSWORD_BYTES = 72


def validate_username(value):
    """
    Username must contain only English letters and numbers.
    Leading and trailing spaces are ignored.
    """
    username = value.strip()

    if not re.fullmatch(r"[A-Za-z0-9]+", username):
        raise ValidationError(
            "Username can only contain English letters and numbers."
        )


def validate_role(value):
    """
    User role must be client or freelancer.
    Role validation is case-insensitive.
    """
    allowed_roles = {"client", "freelancer"}

    if value.strip().lower() not in allowed_roles:
        raise ValidationError(
            "Role must be either client or freelancer."
        )


def validate_password_byte_length(value):
    """
    bcrypt supports a maximum password length of 72 UTF-8 bytes.
    """
    try:
        password_bytes = value.encode("utf-8")
    except (AttributeError, UnicodeEncodeError):
        raise ValidationError("Password contains invalid characters.")

    if len(password_bytes) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValidationError(
            "Password cannot exceed 72 bytes when encoded as UTF-8."
        )


def validate_password_value(value):
    """
    Validate password length and Django's configured password rules.
    """
    validate_password_byte_length(value)
    validate_password(value)


def validate_skills(skills):
    """
    A freelancer can select at most 15 skills.
    """
    if not isinstance(skills, (list, tuple)):
        raise ValidationError(
            "Skills must be provided as a list."
        )

    if len(skills) > 15:
        raise ValidationError(
            "A freelancer cannot select more than 15 skills."
        )
