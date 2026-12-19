import os
import io
import json
import zipfile

from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from marketplace.models import Message, Submission, Review


# =========================
# Submission File Validation
# =========================

ALLOWED_SUBMISSION_EXTENSIONS = {
    ".pdf",
    ".doc", ".docx",
    ".xls", ".xlsx",
    ".ppt", ".pptx",
    ".zip", ".rar", ".7z",
    ".png", ".jpg", ".jpeg", ".gif",
    ".txt", ".csv",
    ".py", ".js", ".ts",
    ".html", ".css", ".json", ".sql",
}


def _read_file_content(uploaded_file):
    """
    Read the uploaded file and restore its original position.
    """
    uploaded_file.seek(0)
    content = uploaded_file.read()
    uploaded_file.seek(0)
    return content


def _is_valid_image(content, expected_format):
    """
    Verify that the file is a real image and matches its extension.
    """
    try:
        image = Image.open(io.BytesIO(content))
        actual_format = image.format
        image.verify()

        return actual_format == expected_format

    except (UnidentifiedImageError, OSError, ValueError):
        return False


def _is_valid_office_file(content, extension):
    """
    Validate modern Office files by checking their ZIP structure.
    """
    required_entries = {
        ".docx": "word/document.xml",
        ".xlsx": "xl/workbook.xml",
        ".pptx": "ppt/presentation.xml",
    }

    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = archive.namelist()

            return (
                "[Content_Types].xml" in names
                and required_entries[extension] in names
            )

    except (zipfile.BadZipFile, KeyError, OSError):
        return False


def _is_valid_text_file(content, extension):
    """
    Validate text-based files using UTF-8 decoding.
    """
    if b"\x00" in content:
        return False

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False

    if not text.strip():
        return False

    if extension == ".json":
        try:
            json.loads(text)
        except json.JSONDecodeError:
            return False

    return True


def validate_submission_file(uploaded_file):

    max_size = 20 * 1024 * 1024

    if uploaded_file.size > max_size:
        raise serializers.ValidationError(
            "حجم فایل نباید بیشتر از ۲۰ مگابایت باشد."
        )

    extension = os.path.splitext(uploaded_file.name)[1].lower()

    if extension not in ALLOWED_SUBMISSION_EXTENSIONS:
        raise serializers.ValidationError(
            "فرمت این فایل مجاز نیست."
        )

    content = _read_file_content(uploaded_file)

    if not content:
        raise serializers.ValidationError(
            "ارسال فایل خالی مجاز نیست."
        )

    valid = False

    # PDF
    if extension == ".pdf":
        valid = content.startswith(b"%PDF-")

    # Images
    elif extension in {".png", ".jpg", ".jpeg", ".gif"}:
        expected_formats = {
            ".png": "PNG",
            ".jpg": "JPEG",
            ".jpeg": "JPEG",
            ".gif": "GIF",
        }

        valid = _is_valid_image(
            content,
            expected_formats[extension],
        )

    # ZIP
    elif extension == ".zip":
        valid = zipfile.is_zipfile(io.BytesIO(content))

    # 7-Zip
    elif extension == ".7z":
        valid = content.startswith(b"7z\xbc\xaf\x27\x1c")

    # RAR
    elif extension == ".rar":
        valid = content.startswith((
            b"Rar!\x1a\x07\x00",
            b"Rar!\x1a\x07\x01\x00",
        ))

    # Modern Microsoft Office formats
    elif extension in {".docx", ".xlsx", ".pptx"}:
        valid = _is_valid_office_file(content, extension)

    # Older Microsoft Office formats
    elif extension in {".doc", ".xls", ".ppt"}:
        valid = content.startswith(
            b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
        )

    # Text and source-code formats
    elif extension in {
        ".txt", ".csv",
        ".py", ".js", ".ts",
        ".html", ".css", ".json", ".sql",
    }:
        valid = _is_valid_text_file(content, extension)

    if not valid:
        raise serializers.ValidationError(
            "محتوای فایل با پسوند آن مطابقت ندارد."
        )

    return uploaded_file


# =========================
# Messages
# =========================

class MessageCreateSerializer(serializers.Serializer):

    message_text = serializers.CharField(
        trim_whitespace=True,
        allow_blank=False,
    )


class MessageReadSerializer(serializers.ModelSerializer):

    project_id = serializers.IntegerField(read_only=True)

    sender_user_id = serializers.IntegerField(
        source="sender.user_id",
        read_only=True,
    )

    sender_username = serializers.CharField(
        source="sender.username",
        read_only=True,
    )

    class Meta:
        model = Message
        fields = [
            "message_id",
            "project_id",
            "sender_user_id",
            "sender_username",
            "message_text",
            "sent_at",
            "read_at",
        ]
        read_only_fields = fields


# =========================
# Submissions
# =========================

class SubmissionCreateSerializer(serializers.Serializer):

    title = serializers.CharField(
        max_length=200,
        trim_whitespace=True,
    )

    description = serializers.CharField(
        trim_whitespace=True,
    )

    uploaded_file = serializers.FileField(
        required=False,
        allow_null=True,
        validators=[validate_submission_file],
    )

    file_url = serializers.URLField(
        required=False,
        allow_null=True,
        allow_blank=True,
    )

    external_link = serializers.URLField(
        required=False,
        allow_null=True,
        allow_blank=True,
    )

    def validate(self, attrs):

        if not any([
            attrs.get("uploaded_file"),
            attrs.get("file_url"),
            attrs.get("external_link"),
        ]):
            raise serializers.ValidationError({
                "uploaded_file": (
                    "ارسال حداقل یکی از موارد فایل بارگذاری‌شده، "
                    "نشانی فایل یا پیوند خارجی الزامی است."
                )
            })

        return attrs


class SubmissionReadSerializer(serializers.ModelSerializer):

    project_id = serializers.IntegerField(read_only=True)

    submitted_by_user_id = serializers.IntegerField(
        source="submitted_by.user.user_id",
        read_only=True,
    )

    reviewed_by_user_id = serializers.IntegerField(
        source="reviewed_by.user_id",
        read_only=True,
        allow_null=True,
    )

    uploaded_file = serializers.FileField(
        read_only=True,
    )

    class Meta:
        model = Submission
        fields = [
            "submission_id",
            "project_id",
            "version_number",
            "title",
            "description",
            "file_url",
            "external_link",
            "uploaded_file",
            "status",
            "submitted_at",
            "submitted_by_user_id",
            "reviewed_by_user_id",
            "reviewed_at",
            "review_feedback",
        ]
        read_only_fields = fields


class SubmissionDecisionSerializer(serializers.Serializer):

    action = serializers.ChoiceField(
        choices=["approve", "request_revision"],
    )

    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
    )

    def validate(self, attrs):

        if (
            attrs["action"] == "request_revision"
            and not attrs.get("feedback", "").strip()
        ):
            raise serializers.ValidationError({
                "feedback": (
                    "هنگام درخواست اصلاح، ارائه توضیحات الزامی است."
                )
            })

        return attrs


# =========================
# Reviews
# =========================

class ReviewCreateSerializer(serializers.Serializer):

    rating = serializers.IntegerField(
        min_value=1,
        max_value=5,
    )

    comment = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
    )


class ReviewReadSerializer(serializers.ModelSerializer):

    project_id = serializers.IntegerField(read_only=True)

    reviewer_user_id = serializers.IntegerField(
        source="reviewer.user_id",
        read_only=True,
    )

    reviewee_user_id = serializers.IntegerField(
        source="reviewee.user_id",
        read_only=True,
    )

    reviewer_username = serializers.CharField(
        source="reviewer.username",
        read_only=True,
    )

    reviewee_username = serializers.CharField(
        source="reviewee.username",
        read_only=True,
    )

    class Meta:
        model = Review
        fields = [
            "review_id",
            "project_id",
            "reviewer_user_id",
            "reviewer_username",
            "reviewee_user_id",
            "reviewee_username",
            "rating",
            "comment",
            "created_at",
        ]
        read_only_fields = fields