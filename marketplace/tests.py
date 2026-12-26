from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework import serializers

from marketplace.models import Project
from marketplace.serializers import ProjectWriteSerializer, ProposalCreateSerializer
from django.core.files.uploadedfile import SimpleUploadedFile

from marketplace.workspace_serializers import (
    MessageCreateSerializer,
    SubmissionCreateSerializer,
    SubmissionDecisionSerializer,
    ReviewCreateSerializer,
)

from accounts.permissions import (
    has_role,
    IsMarketplaceAuthenticated,
    IsNotAdmin,
    IsClient,
    IsFreelancer,
)

from unittest.mock import patch

from marketplace.workspace_views import is_workspace_member

class ProjectWriteSerializerTests(SimpleTestCase):
    def test_draft_can_be_incomplete(self):
        serializer = ProjectWriteSerializer(data={"status": Project.Status.DRAFT})
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_zero_budget_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "pricing_type": Project.PricingType.FIXED,
            "budget_min": "0",
            "budget_max": "100",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_min", serializer.errors)

    def test_minimum_budget_cannot_exceed_maximum(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "pricing_type": Project.PricingType.FIXED,
            "budget_min": "200",
            "budget_max": "100",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_max", serializer.errors)


class ProposalCreateSerializerTests(SimpleTestCase):
    def test_fixed_price_project_requires_positive_fixed_price(self):
        project = SimpleNamespace(pricing_type=Project.PricingType.FIXED)
        serializer = ProposalCreateSerializer(
            data={"proposed_price": "0", "estimated_days": 5},
            context={"project": project},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("proposed_price", serializer.errors)

    def test_hourly_project_requires_hourly_rate(self):
        project = SimpleNamespace(pricing_type=Project.PricingType.HOURLY)
        serializer = ProposalCreateSerializer(
            data={"proposed_price": "100", "estimated_days": 5},
            context={"project": project},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("proposed_hourly_price", serializer.errors)

    def test_valid_fixed_price_proposal(self):
        project = SimpleNamespace(pricing_type=Project.PricingType.FIXED)
        serializer = ProposalCreateSerializer(
            data={"proposed_price": "250.00", "estimated_days": 7},
            context={"project": project},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)



class AdditionalProjectWriteSerializerTests(SimpleTestCase):

    def test_invalid_pricing_type_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "pricing_type": "Auction",
            "status": Project.Status.DRAFT,
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("pricing_type", serializer.errors)

    def test_negative_minimum_budget_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "budget_min": "-1",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_min", serializer.errors)

    def test_negative_maximum_budget_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "budget_max": "-1",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_max", serializer.errors)

    def test_open_status_is_rejected_on_project_creation(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.OPEN,
            "title": "A valid title",
            "description": "A valid description",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_project_status_cannot_be_arbitrary(self):
        serializer = ProjectWriteSerializer(data={
            "status": "Archived",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_status_cannot_be_changed_through_project_update(self):
        project = SimpleNamespace(
            title="Title",
            description="Description",
            pricing_type=Project.PricingType.FIXED,
            budget_min=10,
            budget_max=20,
            status=Project.Status.DRAFT,
            categories=SimpleNamespace(exists=lambda: True),
            skills=SimpleNamespace(exists=lambda: True),
        )

        serializer = ProjectWriteSerializer(
            project,
            data={"status": Project.Status.DRAFT},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_open_project_cannot_be_updated_with_blank_title(self):
        project = SimpleNamespace(
            title="Existing title",
            description="Existing description",
            pricing_type=Project.PricingType.FIXED,
            budget_min=100,
            budget_max=200,
            status=Project.Status.OPEN,
            categories=SimpleNamespace(exists=lambda: True),
            skills=SimpleNamespace(exists=lambda: True),
        )

        serializer = ProjectWriteSerializer(
            project,
            data={"title": "   "},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("title", serializer.errors)

    def test_open_project_cannot_remove_all_categories(self):
        project = SimpleNamespace(
            title="Existing title",
            description="Existing description",
            pricing_type=Project.PricingType.FIXED,
            budget_min=100,
            budget_max=200,
            status=Project.Status.OPEN,
            categories=SimpleNamespace(exists=lambda: True),
            skills=SimpleNamespace(exists=lambda: True),
        )

        serializer = ProjectWriteSerializer(
            project,
            data={"categories": []},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("categories", serializer.errors)


# =====================================================
# WORKSPACE SERIALIZER TESTS
# =====================================================

class MessageCreateSerializerTests(SimpleTestCase):

    def test_valid_message(self):
        serializer = MessageCreateSerializer(data={
            "message_text": "Hello, this is a test message."
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_empty_message_is_rejected(self):
        serializer = MessageCreateSerializer(data={
            "message_text": ""
        })
        self.assertFalse(serializer.is_valid())

    def test_whitespace_message_is_rejected(self):
        serializer = MessageCreateSerializer(data={
            "message_text": "     "
        })
        self.assertFalse(serializer.is_valid())

    def test_missing_message_is_rejected(self):
        serializer = MessageCreateSerializer(data={})
        self.assertFalse(serializer.is_valid())


class SubmissionCreateSerializerTests(SimpleTestCase):

    def get_data(self, **extra):
        data = {
            "title": "Project delivery",
            "description": "First version of the project.",
        }
        data.update(extra)
        return data

def test_valid_submission_with_file(self):
    pdf_content = (
        b"%PDF-1.4\n"
        b"1 0 obj\n"
        b"<< /Type /Catalog >>\n"
        b"endobj\n"
        b"%%EOF"
    )

    uploaded_file = SimpleUploadedFile(
        "report.pdf",
        pdf_content,
        content_type="application/pdf",
    )

    serializer = SubmissionCreateSerializer(data={
        "title": "Project delivery",
        "description": "First version of the project.",
        "uploaded_file": uploaded_file,
    })

    self.assertTrue(serializer.is_valid(), serializer.errors)


def test_fake_pdf_file_is_rejected(self):
    uploaded_file = SimpleUploadedFile(
        "fake.pdf",
        b"This is actually a text file, not a PDF.",
        content_type="application/pdf",
    )

    serializer = SubmissionCreateSerializer(data={
        "title": "Project delivery",
        "description": "First version.",
        "uploaded_file": uploaded_file,
    })

    self.assertFalse(serializer.is_valid())
    self.assertIn("uploaded_file", serializer.errors)


def test_fake_jpg_file_is_rejected(self):
    uploaded_file = SimpleUploadedFile(
        "fake.jpg",
        b"This is not an image.",
        content_type="image/jpeg",
    )

    serializer = SubmissionCreateSerializer(data={
        "title": "Project delivery",
        "description": "First version.",
        "uploaded_file": uploaded_file,
    })

    self.assertFalse(serializer.is_valid())
    self.assertIn("uploaded_file", serializer.errors)


    def test_valid_submission_with_file_url(self):
        serializer = SubmissionCreateSerializer(
            data=self.get_data(
                file_url="https://example.com/report.pdf"
            )
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_valid_submission_with_external_link(self):
        serializer = SubmissionCreateSerializer(
            data=self.get_data(
                external_link="https://github.com/example/project"
            )
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_submission_without_file_or_link_is_rejected(self):
        serializer = SubmissionCreateSerializer(
            data=self.get_data()
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_file_extension_is_rejected(self):
        uploaded_file = SimpleUploadedFile(
            "malware.exe",
            b"test content",
        )

        serializer = SubmissionCreateSerializer(
            data=self.get_data(uploaded_file=uploaded_file)
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("uploaded_file", serializer.errors)

    def test_file_larger_than_20_mb_is_rejected(self):
        uploaded_file = SimpleUploadedFile(
            "large.pdf",
            b"x" * (20 * 1024 * 1024 + 1),
        )

        serializer = SubmissionCreateSerializer(
            data=self.get_data(uploaded_file=uploaded_file)
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("uploaded_file", serializer.errors)

    def test_allowed_file_extension_is_accepted(self):
        uploaded_file = SimpleUploadedFile(
            "source.py",
            b"print('hello')",
        )

        serializer = SubmissionCreateSerializer(
            data=self.get_data(uploaded_file=uploaded_file)
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)


class SubmissionDecisionSerializerTests(SimpleTestCase):

    def test_valid_approve_action(self):
        serializer = SubmissionDecisionSerializer(data={
            "action": "approve"
        })
        self.assertTrue(serializer.is_valid())

    def test_valid_revision_request(self):
        serializer = SubmissionDecisionSerializer(data={
            "action": "request_revision",
            "feedback": "Please fix the reported issues."
        })
        self.assertTrue(serializer.is_valid())

    def test_revision_without_feedback_is_rejected(self):
        serializer = SubmissionDecisionSerializer(data={
            "action": "request_revision"
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("feedback", serializer.errors)

    def test_blank_revision_feedback_is_rejected(self):
        serializer = SubmissionDecisionSerializer(data={
            "action": "request_revision",
            "feedback": "    "
        })
        self.assertFalse(serializer.is_valid())

    def test_invalid_action_is_rejected(self):
        serializer = SubmissionDecisionSerializer(data={
            "action": "reject"
        })
        self.assertFalse(serializer.is_valid())

    def test_missing_action_is_rejected(self):
        serializer = SubmissionDecisionSerializer(data={})
        self.assertFalse(serializer.is_valid())


class ReviewCreateSerializerTests(SimpleTestCase):

    def test_valid_review(self):
        serializer = ReviewCreateSerializer(data={
            "rating": 5,
            "comment": "Excellent work."
        })
        self.assertTrue(serializer.is_valid())

    def test_review_without_comment_is_valid(self):
        serializer = ReviewCreateSerializer(data={
            "rating": 4
        })
        self.assertTrue(serializer.is_valid())

    def test_rating_below_one_is_rejected(self):
        serializer = ReviewCreateSerializer(data={
            "rating": 0
        })
        self.assertFalse(serializer.is_valid())

    def test_rating_above_five_is_rejected(self):
        serializer = ReviewCreateSerializer(data={
            "rating": 6
        })
        self.assertFalse(serializer.is_valid())

    def test_missing_rating_is_rejected(self):
        serializer = ReviewCreateSerializer(data={
            "comment": "Good work."
        })
        self.assertFalse(serializer.is_valid())


# =====================================================
# MARKETPLACE PERMISSION TESTS
# =====================================================

class MarketplaceAuthenticationPermissionTests(SimpleTestCase):

    def test_authenticated_user_is_allowed(self):
        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10)
        )

        self.assertTrue(
            IsMarketplaceAuthenticated().has_permission(
                request, None
            )
        )

    def test_user_without_id_is_rejected(self):
        request = SimpleNamespace(
            user=SimpleNamespace()
        )

        self.assertFalse(
            IsMarketplaceAuthenticated().has_permission(
                request, None
            )
        )

    def test_none_user_is_rejected(self):
        request = SimpleNamespace(user=None)

        self.assertFalse(
            IsMarketplaceAuthenticated().has_permission(
                request, None
            )
        )


class AdditionalRolePermissionTests(SimpleTestCase):

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_has_role_returns_true(self, mock_filter):
        mock_filter.return_value.exists.return_value = True

        user = SimpleNamespace(user_id=10)

        self.assertTrue(has_role(user, "Client"))

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_has_role_returns_false(self, mock_filter):
        mock_filter.return_value.exists.return_value = False

        user = SimpleNamespace(user_id=10)

        self.assertFalse(has_role(user, "Client"))

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_has_role_does_not_query_without_user_id(self, mock_filter):
        user = SimpleNamespace()

        self.assertFalse(has_role(user, "Client"))
        mock_filter.assert_not_called()

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_client_permission(self, mock_filter):
        mock_filter.return_value.exists.return_value = True

        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10),
            session={"marketplace_active_role": "client"}
        )

        self.assertTrue(IsClient().has_permission(request, None))

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_freelancer_permission(self, mock_filter):
        mock_filter.return_value.exists.return_value = True

        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10),
            session={"marketplace_active_role": "freelancer"}
        )

        self.assertTrue(IsFreelancer().has_permission(request, None))

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_client_permission_denied_without_role(self, mock_filter):
        mock_filter.return_value.exists.return_value = False

        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10)
        )

        self.assertFalse(
            IsClient().has_permission(request, None)
        )

    @patch("accounts.permissions.UserRole.objects.filter")
    def test_freelancer_permission_denied_without_role(self, mock_filter):
        mock_filter.return_value.exists.return_value = False

        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10)
        )

        self.assertFalse(
            IsFreelancer().has_permission(request, None)
        )

    @patch("accounts.permissions.is_admin_user")
    def test_admin_is_denied(self, mock_is_admin):
        mock_is_admin.return_value = True

        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10)
        )

        self.assertFalse(
            IsNotAdmin().has_permission(request, None)
        )

    @patch("accounts.permissions.is_admin_user")
    def test_non_admin_is_allowed(self, mock_is_admin):
        mock_is_admin.return_value = False

        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10)
        )

        self.assertTrue(
            IsNotAdmin().has_permission(request, None)
        )


# =====================================================
# WORKSPACE MEMBERSHIP TESTS
# =====================================================

class WorkspaceMembershipTests(SimpleTestCase):

    def setUp(self):
        self.project = SimpleNamespace(
            client=SimpleNamespace(user_id=10)
        )

        self.accepted_proposal = SimpleNamespace(
            freelancer=SimpleNamespace(user_id=20)
        )

    def test_client_is_workspace_member(self):
        request = SimpleNamespace(
            user=SimpleNamespace(user_id=10)
        )

        self.assertTrue(
            is_workspace_member(
                request,
                self.project,
                self.accepted_proposal,
            )
        )

    def test_freelancer_is_workspace_member(self):
        request = SimpleNamespace(
            user=SimpleNamespace(user_id=20)
        )

        self.assertTrue(
            is_workspace_member(
                request,
                self.project,
                self.accepted_proposal,
            )
        )

    def test_outsider_is_not_workspace_member(self):
        request = SimpleNamespace(
            user=SimpleNamespace(user_id=30)
        )

        self.assertFalse(
            is_workspace_member(
                request,
                self.project,
                self.accepted_proposal,
            )
        )
