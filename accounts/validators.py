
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
            "نام کاربری فقط می‌تواند شامل حروف انگلیسی و اعداد باشد."
        )


def validate_role(value):
    """
    User role may be client, freelancer, or both.
    Role validation is case-insensitive.
    """
    allowed_roles = {"client", "freelancer", "both"}

    if value.strip().lower() not in allowed_roles:
        raise ValidationError(
            "نقش انتخاب‌شده معتبر نیست. نقش باید کارفرما، فریلنسر یا هر دو باشد."
        )


def validate_password_byte_length(value):
    """
    bcrypt supports a maximum password length of 72 UTF-8 bytes.
    """
    try:
        password_bytes = value.encode("utf-8")
    except (AttributeError, UnicodeEncodeError):
        raise ValidationError(
            "رمز عبور شامل نویسه‌های نامعتبر است."
        )

    if len(password_bytes) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValidationError(
            "طول رمز عبور پس از تبدیل به UTF-8 نباید بیشتر از ۷۲ بایت باشد."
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
            "مهارت‌ها باید به‌صورت یک فهرست ارسال شوند."
        )

    if len(skills) > 15:
        raise ValidationError(
            "هر فریلنسر حداکثر می‌تواند ۱۵ مهارت انتخاب کند."
        )
