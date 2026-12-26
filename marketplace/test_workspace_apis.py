from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch

from rest_framework import status
from rest_framework.test import APIClient

from datetime import timedelta

from hiring.models import Offer, Contract

from accounts.models import User, ClientProfile, FreelancerProfile
from marketplace.models import (
    Project,
    Proposal,
    Message,
    Submission,
    Review,
)


class WorkspaceAPITests(TestCase):

    def setUp(self):
        self.api = APIClient()

        # جلوگیری از وابستگی تست‌های کاربران عادی به جدول UserRole
        self.admin_permission_patch = patch(
            "accounts.permissions.is_admin_user",
            return_value=False,
        )
        self.admin_permission_patch.start()
        self.addCleanup(self.admin_permission_patch.stop)

        self.client_user = self.create_user("client")
        self.freelancer_user = self.create_user("freelancer")
        self.outsider_user = self.create_user("outsider")
        self.admin_user = self.create_user("admin")

        self.client_profile = ClientProfile.objects.create(
            user=self.client_user,
            company_name="Test Company",
            description="Test client profile",
        )

        self.freelancer_profile = FreelancerProfile.objects.create(
            user=self.freelancer_user,
            certificates="",
            bio="Test freelancer",
            location="Test City",
            education="",
            headline="Backend Developer",
        )

        self.project = self.create_project()

        self.proposal = self.create_accepted_proposal()

    # ---------------------------------------------------------
    # Helper methods
    # ---------------------------------------------------------

    def create_user(self, username):
        return User.objects.create(
            username=username,
            email=f"{username}@example.com",
            phonenumber=None,
            password_hash="test-password-hash",
            created_at=timezone.now(),
            account_status="Active",
            first_name=username.title(),
            last_name="Test",
        )

    def create_project(self, project_status=None):
        return Project.objects.create(
            client=self.client_profile,
            title="Test Project",
            description="Project description",
            budget_min="100.00",
            budget_max="500.00",
            status=project_status or Project.Status.IN_PROGRESS,
            created_at=timezone.now(),
            updated_at=timezone.now(),
            deadline=None,
            pricing_type=Project.PricingType.FIXED,
        )

    def create_accepted_proposal(self, project=None):
        return Proposal.objects.create(
            project=project or self.project,
            freelancer=self.freelancer_profile,
            cover_letter="I can do this project.",
            proposed_price="250.00",
            proposed_hourly_price=None,
            status=Proposal.Status.ACCEPTED,
            estimated_days=7,
            submitted_at=timezone.now(),
        )

    def create_submission(
        self,
        version=1,
        submission_status=Submission.Status.SUBMITTED,
        project=None,
    ):
        return Submission.objects.create(
            project=project or self.project,
            submitted_by=self.freelancer_profile,
            version_number=version,
            title=f"Submission version {version}",
            description="Submission description",
            file_url=f"https://example.com/file{version}.zip",
            external_link=None,
            status=submission_status,
        )

    def authenticate(self, user):
        self.api.force_authenticate(user=user)

    def messages_url(self, project=None):
        return reverse(
            "project-messages",
            kwargs={
                "project_id": (project or self.project).project_id
            },
        )

    def mark_read_url(self, project=None):
        return reverse(
            "mark-project-messages-read",
            kwargs={
                "project_id": (project or self.project).project_id
            },
        )

    def submissions_url(self, project=None):
        return reverse(
            "project-submissions",
            kwargs={
                "project_id": (project or self.project).project_id
            },
        )

    def decision_url(self, submission):
        return reverse(
            "submission-decision",
            kwargs={
                "submission_id": submission.submission_id
            },
        )

    def reviews_url(self, project=None):
        return reverse(
            "project-reviews",
            kwargs={
                "project_id": (project or self.project).project_id
            },
        )

    # =========================================================
    # MESSAGES TESTS
    # =========================================================

    def test_employer_can_send_message(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.messages_url(),
            {"message_text": "Hello freelancer"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            response.data["sender_user_id"],
            self.client_user.user_id,
        )
        self.assertEqual(
            response.data["message_text"],
            "Hello freelancer",
        )

        self.assertTrue(
            Message.objects.filter(
                project=self.project,
                sender=self.client_user,
            ).exists()
        )

    def test_freelancer_can_send_message(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.messages_url(),
            {"message_text": "I started working"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            response.data["sender_user_id"],
            self.freelancer_user.user_id,
        )

    def test_message_text_is_required(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.messages_url(),
            {"message_text": "   "},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_outsider_cannot_send_message(self):
        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.messages_url(),
            {"message_text": "Unauthorized message"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_outsider_cannot_read_messages(self):
        self.authenticate(self.outsider_user)

        response = self.api.get(self.messages_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_member_can_read_messages(self):
        Message.objects.create(
            project=self.project,
            sender=self.client_user,
            message_text="Message one",
        )

        Message.objects.create(
            project=self.project,
            sender=self.freelancer_user,
            message_text="Message two",
        )

        self.authenticate(self.client_user)

        response = self.api.get(self.messages_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_unread_count_excludes_own_messages(self):
        Message.objects.create(
            project=self.project,
            sender=self.client_user,
            message_text="My message",
        )

        Message.objects.create(
            project=self.project,
            sender=self.freelancer_user,
            message_text="Incoming message",
        )

        self.authenticate(self.client_user)

        response = self.api.get(self.messages_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 1)

    def test_mark_messages_as_read(self):
        own_message = Message.objects.create(
            project=self.project,
            sender=self.client_user,
            message_text="My message",
        )

        incoming_message = Message.objects.create(
            project=self.project,
            sender=self.freelancer_user,
            message_text="Incoming message",
        )

        self.authenticate(self.client_user)

        response = self.api.post(
            self.mark_read_url(),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["updated_count"], 1)

        own_message.refresh_from_db()
        incoming_message.refresh_from_db()

        self.assertIsNone(own_message.read_at)
        self.assertIsNotNone(incoming_message.read_at)

    def test_outsider_cannot_mark_messages_as_read(self):
        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.mark_read_url(),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_messages_not_allowed_for_draft_project(self):
        self.project.status = Project.Status.DRAFT
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.messages_url(),
            {"message_text": "Hello"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_messages_not_allowed_for_cancelled_project(self):
        self.project.status = Project.Status.CANCELLED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.messages_url(),
            {"message_text": "Hello"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_unknown_project_returns_404_for_messages(self):
        self.authenticate(self.client_user)

        response = self.api.get(
            reverse(
                "project-messages",
                kwargs={"project_id": 999999},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_workspace_requires_accepted_proposal(self):
        project_without_accepted_proposal = self.create_project()

        self.authenticate(self.client_user)

        response = self.api.get(
            self.messages_url(project_without_accepted_proposal)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_admin_cannot_use_workspace(self):
        self.authenticate(self.admin_user)

        with patch(
            "accounts.permissions.is_admin_user",
            return_value=True,
        ):
            response = self.api.get(self.messages_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # =========================================================
    # SUBMISSIONS TESTS
    # =========================================================

    def test_freelancer_can_create_first_submission(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "First delivery",
                "description": "Initial project delivery",
                "file_url": "https://example.com/first.zip",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["version_number"], 1)

        self.project.refresh_from_db()

        self.assertEqual(
            self.project.status,
            Project.Status.SUBMITTED,
        )

    def test_submission_requires_file_or_external_link(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Delivery",
                "description": "No file or link",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_submission_accepts_external_link(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Online delivery",
                "description": "Project link",
                "external_link": "https://example.com/demo",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            response.data["external_link"],
            "https://example.com/demo",
        )

    def test_submission_rejects_invalid_file_url(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Invalid delivery",
                "description": "Invalid URL",
                "file_url": "not-a-valid-url",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_employer_cannot_submit_work(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Employer submission",
                "description": "Should not be allowed",
                "file_url": "https://example.com/file.zip",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_outsider_cannot_submit_work(self):
        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Unauthorized submission",
                "description": "Not a participant",
                "file_url": "https://example.com/file.zip",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_second_initial_submission_is_rejected(self):
        self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Second delivery",
                "description": "Duplicate initial submission",
                "file_url": "https://example.com/second.zip",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_submission_not_allowed_after_completion(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Late delivery",
                "description": "Project already completed",
                "file_url": "https://example.com/late.zip",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_member_can_list_submissions(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.get(self.submissions_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["submission_id"],
            submission.submission_id,
        )

    def test_outsider_cannot_list_submissions(self):
        self.authenticate(self.outsider_user)

        response = self.api.get(self.submissions_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_employer_can_request_revision(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.decision_url(submission),
            {
                "action": "request_revision",
                "feedback": "Please fix the errors.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        submission.refresh_from_db()
        self.project.refresh_from_db()

        self.assertEqual(
            submission.status,
            Submission.Status.REVISION_REQUESTED,
        )
        self.assertEqual(
            self.project.status,
            Project.Status.REVISION_REQUESTED,
        )
        self.assertEqual(
            submission.review_feedback,
            "Please fix the errors.",
        )
        self.assertEqual(
            submission.reviewed_by_id,
            self.client_user.user_id,
        )
        self.assertIsNotNone(submission.reviewed_at)

    def test_revision_request_requires_feedback(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.decision_url(submission),
            {
                "action": "request_revision",
                "feedback": "   ",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_freelancer_can_resubmit_after_revision_request(self):
        first_submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        decision_response = self.api.post(
            self.decision_url(first_submission),
            {
                "action": "request_revision",
                "feedback": "Please update the documentation.",
            },
            format="json",
        )

        self.assertEqual(
            decision_response.status_code,
            status.HTTP_200_OK,
        )

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.submissions_url(),
            {
                "title": "Revised delivery",
                "description": "Updated version",
                "file_url": "https://example.com/revised.zip",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["version_number"], 2)

        self.project.refresh_from_db()

        self.assertEqual(
            self.project.status,
            Project.Status.SUBMITTED,
        )
        self.assertEqual(
            Submission.objects.filter(project=self.project).count(),
            2,
        )

    def test_only_employer_can_decide_submission(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.decision_url(submission),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_outsider_cannot_decide_submission(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.decision_url(submission),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_employer_can_approve_submission(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.decision_url(submission),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        submission.refresh_from_db()
        self.project.refresh_from_db()

        self.assertEqual(
            submission.status,
            Submission.Status.APPROVED,
        )
        self.assertEqual(
            self.project.status,
            Project.Status.COMPLETED,
        )

    def test_old_submission_cannot_be_decided(self):
        first_submission = self.create_submission(version=1)
        self.create_submission(version=2)

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.decision_url(first_submission),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_submission_cannot_be_decided_twice(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        first_response = self.api.post(
            self.decision_url(submission),
            {
                "action": "request_revision",
                "feedback": "Please revise.",
            },
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        second_response = self.api.post(
            self.decision_url(submission),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_invalid_submission_decision_action(self):
        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.decision_url(submission),
            {"action": "reject"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unknown_submission_returns_404(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            reverse(
                "submission-decision",
                kwargs={"submission_id": 999999},
            ),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    # =========================================================
    # REVIEWS TESTS
    # =========================================================

    def test_review_not_allowed_before_project_completion(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.reviews_url(),
            {
                "rating": 5,
                "comment": "Great work",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_employer_can_review_freelancer(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.reviews_url(),
            {
                "rating": 5,
                "comment": "Excellent work",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(
            response.data["reviewer_user_id"],
            self.client_user.user_id,
        )
        self.assertEqual(
            response.data["reviewee_user_id"],
            self.freelancer_user.user_id,
        )

    def test_freelancer_can_review_employer(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.reviews_url(),
            {
                "rating": 4,
                "comment": "Good employer",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(
            response.data["reviewer_user_id"],
            self.freelancer_user.user_id,
        )
        self.assertEqual(
            response.data["reviewee_user_id"],
            self.client_user.user_id,
        )

    def test_rating_must_be_at_least_one(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.reviews_url(),
            {"rating": 0},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_rating_must_not_exceed_five(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.reviews_url(),
            {"rating": 6},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_rating_must_be_integer(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.reviews_url(),
            {"rating": "excellent"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_user_cannot_submit_duplicate_review(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        first_response = self.api.post(
            self.reviews_url(),
            {"rating": 5, "comment": "First review"},
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )

        second_response = self.api.post(
            self.reviews_url(),
            {"rating": 4, "comment": "Second review"},
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_409_CONFLICT,
        )

        self.assertEqual(
            Review.objects.filter(
                project=self.project,
                reviewer=self.client_user,
            ).count(),
            1,
        )

    def test_both_participants_can_review_each_other(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        employer_response = self.api.post(
            self.reviews_url(),
            {"rating": 5, "comment": "Good freelancer"},
            format="json",
        )

        self.assertEqual(
            employer_response.status_code,
            status.HTTP_201_CREATED,
        )

        self.authenticate(self.freelancer_user)

        freelancer_response = self.api.post(
            self.reviews_url(),
            {"rating": 4, "comment": "Good employer"},
            format="json",
        )

        self.assertEqual(
            freelancer_response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            Review.objects.filter(project=self.project).count(),
            2,
        )

    def test_outsider_cannot_create_review(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.reviews_url(),
            {"rating": 5, "comment": "Unauthorized review"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_member_can_list_reviews(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        Review.objects.create(
            project=self.project,
            reviewer=self.client_user,
            reviewee=self.freelancer_user,
            rating=5,
            comment="Excellent",
        )

        self.authenticate(self.freelancer_user)

        response = self.api.get(self.reviews_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["rating"], 5)

    def test_outsider_cannot_list_reviews(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.outsider_user)

        response = self.api.get(self.reviews_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unknown_project_returns_404_for_reviews(self):
        self.authenticate(self.client_user)

        response = self.api.get(
            reverse(
                "project-reviews",
                kwargs={"project_id": 999999},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_admin_cannot_create_review(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.admin_user)

        with patch(
            "accounts.permissions.is_admin_user",
            return_value=True,
        ):
            response = self.api.post(
                self.reviews_url(),
                {"rating": 5, "comment": "Admin review"},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_workspace_detail_is_available_to_members_only(self):
        url = reverse(
            "project-workspace-detail",
            kwargs={"project_id": self.project.project_id},
        )

        self.authenticate(self.client_user)
        response = self.api.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["project"]["project_id"], self.project.project_id)
        self.assertEqual(response.data["current_user_role"], "client")

        self.authenticate(self.outsider_user)
        response = self.api.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


    def test_freelancer_with_proposal_can_view_project_after_open_state(self):
        url = reverse(
            "project-detail",
            kwargs={"project_id": self.project.project_id},
        )

        self.authenticate(self.freelancer_user)
        response = self.api.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.authenticate(self.outsider_user)
        response = self.api.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


    def test_pending_proposal_can_be_withdrawn_only_once(self):
        outsider_profile = FreelancerProfile.objects.create(
            user=self.outsider_user,
            certificates="",
            bio="Another freelancer",
            location="Test City",
            education="",
            headline="Designer",
        )
        pending = Proposal.objects.create(
            project=self.project,
            freelancer=outsider_profile,
            cover_letter="Pending offer",
            proposed_price="200.00",
            proposed_hourly_price=None,
            status=Proposal.Status.PENDING,
            estimated_days=5,
            submitted_at=timezone.now(),
        )
        url = reverse("withdraw-proposal", kwargs={"proposal_id": pending.proposal_id})
        self.authenticate(self.outsider_user)

        session = self.api.session
        session["marketplace_active_role"] = "freelancer"
        session.save()

        with patch("accounts.permissions.has_role", return_value=True):
            response = self.api.post(url, {}, format="json")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            pending.refresh_from_db()
            self.assertEqual(pending.status, Proposal.Status.WITHDRAWN)

            response = self.api.post(url, {}, format="json")
            self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_approving_submission_completes_active_contract(self):
        offer = Offer.objects.create(
            proposal=self.proposal,
            project=self.project,
            client=self.client_user,
            freelancer=self.freelancer_user,
            pricing_type=Offer.PricingType.FIXED,
            amount="300.00",
            estimated_days=10,
            contract_terms="Complete the project.",
            status=Offer.Status.ACCEPTED,
        )

        contract = Contract.objects.create(
            project=self.project,
            proposal=self.proposal,
            offer=offer,
            pricing_type=offer.pricing_type,
            price=offer.amount,
            start_date=timezone.localdate(),
            end_date=timezone.localdate() + timedelta(days=10),
            status=Contract.Status.ACTIVE,
            contract_terms=offer.contract_terms,
        )

        submission = self.create_submission()

        self.project.status = Project.Status.SUBMITTED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.decision_url(submission),
            {"action": "approve"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        submission.refresh_from_db()
        self.project.refresh_from_db()
        contract.refresh_from_db()

        self.assertEqual(
            submission.status,
            Submission.Status.APPROVED,
        )

        self.assertEqual(
            self.project.status,
            Project.Status.COMPLETED,
        )

        self.assertEqual(
            contract.status,
            Contract.Status.COMPLETED,
        )