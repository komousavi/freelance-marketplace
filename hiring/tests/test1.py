from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User, ClientProfile, FreelancerProfile
from marketplace.models import Project, Proposal

from hiring.models import (
    ShortlistEntry,
    ProposalConversation,
    ProposalMessage,
    Offer,
    Contract,
    ContractVersion,
    ContractChangeRequest,
)


class HiringAPITests(TestCase):

    def setUp(self):
        self.api = APIClient()

        self.admin_patch = patch(
            "accounts.permissions.is_admin_user",
            return_value=False,
        )
        self.admin_patch.start()
        self.addCleanup(self.admin_patch.stop)

        self.client_user = self.create_user("client")
        self.freelancer_user = self.create_user("freelancer")
        self.outsider_user = self.create_user("outsider")

        self.client_profile = ClientProfile.objects.create(
            user=self.client_user,
            company_name="Test Company",
            description="Test client",
        )

        self.freelancer_profile = self.create_freelancer(
            self.freelancer_user
        )

        self.project = self.create_project()

        self.proposal = self.create_proposal(
            self.project,
            self.freelancer_profile,
        )

        self.role_patch = patch(
            "hiring.views.has_role",
            side_effect=self.fake_has_role,
        )

        self.active_role_patch = patch(
            "hiring.views.get_active_role",
            side_effect=self.fake_active_role,
        )

        self.role_patch.start()
        self.active_role_patch.start()

        self.addCleanup(self.role_patch.stop)
        self.addCleanup(self.active_role_patch.stop)

    # =====================================================
    # HELPERS
    # =====================================================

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

    def create_freelancer(self, user):
        return FreelancerProfile.objects.create(
            user=user,
            certificates="",
            bio="Test freelancer",
            location="Test City",
            education="",
            headline="Backend Developer",
        )

    def create_project(self, project_status=None):
        now = timezone.now()

        return Project.objects.create(
            client=self.client_profile,
            title="Test Project",
            description="Project description",
            budget_min="100.00",
            budget_max="500.00",
            status=project_status or Project.Status.OPEN,
            created_at=now,
            updated_at=now,
            deadline=None,
            pricing_type=Project.PricingType.FIXED,
        )

    def create_proposal(
        self,
        project=None,
        freelancer=None,
        proposal_status=None,
    ):
        return Proposal.objects.create(
            project=project or self.project,
            freelancer=freelancer or self.freelancer_profile,
            cover_letter="I can complete this project.",
            proposed_price="250.00",
            proposed_hourly_price=None,
            status=proposal_status or Proposal.Status.PENDING,
            estimated_days=7,
            submitted_at=timezone.now(),
        )

    def create_offer(
        self,
        proposal=None,
        freelancer_user=None,
        offer_status=None,
    ):
        proposal = proposal or self.proposal

        offer = Offer.objects.create(
            proposal=proposal,
            project=proposal.project,
            client=self.client_user,
            freelancer=(
                freelancer_user or proposal.freelancer.user
            ),
            pricing_type=Offer.PricingType.FIXED,
            amount=Decimal("300.00"),
            estimated_days=10,
            contract_terms="Complete the project as agreed.",
            status=offer_status or Offer.Status.PENDING,
        )

        ContractVersion.objects.create(
            offer=offer,
            version_number=1,
            pricing_type=offer.pricing_type,
            amount=offer.amount,
            estimated_days=offer.estimated_days,
            contract_terms=offer.contract_terms,
            created_by=self.client_user,
            is_current=True,
        )

        return offer

    def authenticate(self, user):
        self.api.force_authenticate(user=user)

    def fake_has_role(self, user, role):
        if user.user_id == self.client_user.user_id:
            return role == "Client"

        if user.user_id == self.freelancer_user.user_id:
            return role == "Freelancer"

        return False

    def fake_active_role(self, request):
        if request.user.user_id == self.client_user.user_id:
            return "client"

        if request.user.user_id == self.freelancer_user.user_id:
            return "freelancer"

        return None

    def shortlist_url(self):
        return reverse(
            "project-shortlist",
            kwargs={"project_id": self.project.project_id},
        )

    def conversation_url(self):
        return reverse(
            "proposal-conversation",
            kwargs={"proposal_id": self.proposal.proposal_id},
        )

    def create_offer_url(self):
        return reverse(
            "create-offer",
            kwargs={"proposal_id": self.proposal.proposal_id},
        )

    def offer_decision_url(self, offer):
        return reverse(
            "offer-decision",
            kwargs={"offer_id": offer.offer_id},
        )

    def revision_requests_url(self, offer):
        return reverse(
            "offer-revision-requests",
            kwargs={"offer_id": offer.offer_id},
        )

    def revision_decision_url(self, offer, change_request):
        return reverse(
            "offer-revision-decision",
            kwargs={
                "offer_id": offer.offer_id,
                "request_id": change_request.request_id,
            },
        )

    # =====================================================
    # 1. SHORTLIST TESTS
    # =====================================================

    def test_client_can_add_freelancer_to_shortlist(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.shortlist_url(),
            {
                "freelancer_id": self.freelancer_profile.freelancer_id
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            ShortlistEntry.objects.filter(
                project=self.project,
                freelancer=self.freelancer_profile,
            ).count(),
            1,
        )

    def test_client_can_list_shortlist(self):
        ShortlistEntry.objects.create(
            project=self.project,
            freelancer=self.freelancer_profile,
            added_by=self.client_user,
        )

        self.authenticate(self.client_user)

        response = self.api.get(self.shortlist_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

    def test_client_can_remove_freelancer_from_shortlist(self):
        ShortlistEntry.objects.create(
            project=self.project,
            freelancer=self.freelancer_profile,
            added_by=self.client_user,
        )

        self.authenticate(self.client_user)

        response = self.api.delete(
            (
                f"{self.shortlist_url()}"
                f"?freelancer_id={self.freelancer_profile.freelancer_id}"
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            ShortlistEntry.objects.filter(
                project=self.project,
                freelancer=self.freelancer_profile,
            ).exists()
        )

    def test_duplicate_shortlist_entry_is_not_created(self):
        self.authenticate(self.client_user)

        first_response = self.api.post(
            self.shortlist_url(),
            {
                "freelancer_id": self.freelancer_profile.freelancer_id
            },
            format="json",
        )

        second_response = self.api.post(
            self.shortlist_url(),
            {
                "freelancer_id": self.freelancer_profile.freelancer_id
            },
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            ShortlistEntry.objects.filter(
                project=self.project,
            ).count(),
            1,
        )

    def test_freelancer_cannot_add_to_shortlist(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.shortlist_url(),
            {
                "freelancer_id": self.freelancer_profile.freelancer_id
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_outsider_cannot_access_shortlist(self):
        self.authenticate(self.outsider_user)

        response = self.api.get(self.shortlist_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_shortlist_requires_pending_proposal(self):
        self.proposal.status = Proposal.Status.REJECTED
        self.proposal.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.shortlist_url(),
            {
                "freelancer_id": self.freelancer_profile.freelancer_id
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_shortlist_not_allowed_for_closed_project(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.shortlist_url(),
            {
                "freelancer_id": self.freelancer_profile.freelancer_id
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    # =====================================================
    # 2. PRE-CONTRACT CONVERSATION TESTS
    # =====================================================

    def test_participant_can_open_conversation(self):
        self.authenticate(self.client_user)

        response = self.api.get(self.conversation_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            ProposalConversation.objects.filter(
                proposal=self.proposal,
            ).exists()
        )

    def test_freelancer_can_send_conversation_message(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.conversation_url(),
            {
                "message_text": "Hello, I can start soon."
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["sender_user_id"],
            self.freelancer_user.user_id,
        )

        self.assertEqual(
            ProposalMessage.objects.filter(
                conversation__proposal=self.proposal,
            ).count(),
            1,
        )

    def test_client_can_send_conversation_message(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.conversation_url(),
            {
                "message_text": "Please explain your proposal."
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["sender_user_id"],
            self.client_user.user_id,
        )

    def test_conversation_message_text_is_required(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.conversation_url(),
            {
                "message_text": "   "
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_outsider_cannot_access_conversation(self):
        self.authenticate(self.outsider_user)

        response = self.api.get(self.conversation_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_outsider_cannot_send_conversation_message(self):
        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.conversation_url(),
            {
                "message_text": "Unauthorized"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_message_marks_incoming_messages_as_read(self):
        self.authenticate(self.client_user)

        first_response = self.api.post(
            self.conversation_url(),
            {
                "message_text": "First message"
            },
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )

        self.authenticate(self.freelancer_user)

        response = self.api.get(self.conversation_url())

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        message = ProposalMessage.objects.get(
            message_id=first_response.data["message_id"]
        )

        self.assertIsNotNone(message.read_at)

    def test_closed_proposal_cannot_receive_new_messages(self):
        self.proposal.status = Proposal.Status.REJECTED
        self.proposal.save(update_fields=["status"])

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.conversation_url(),
            {
                "message_text": "A new message"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    # =====================================================
    # 3. OFFER CREATION TESTS
    # =====================================================

    def test_client_can_create_offer(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 10,
                "contract_terms": "Complete all requirements.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            Offer.objects.filter(
                proposal=self.proposal
            ).count(),
            1,
        )

        self.assertEqual(
            response.data["status"],
            Offer.Status.PENDING,
        )

        offer = Offer.objects.get(
            proposal=self.proposal
        )

        self.assertTrue(
            ContractVersion.objects.filter(
                offer=offer,
                version_number=1,
                is_current=True,
            ).exists()
        )

    def test_duplicate_pending_offer_is_rejected(self):
        self.create_offer()

        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "400.00",
                "estimated_days": 15,
                "contract_terms": "Updated terms.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_freelancer_cannot_create_offer(self):
        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 10,
                "contract_terms": "Terms",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_offer_amount_must_be_positive(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "0",
                "estimated_days": 10,
                "contract_terms": "Terms",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_offer_requires_positive_estimated_days(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 0,
                "contract_terms": "Terms",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_offer_requires_contract_terms(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 10,
                "contract_terms": "   ",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_offer_not_allowed_for_non_open_project(self):
        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 10,
                "contract_terms": "Terms",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_offer_not_allowed_for_non_pending_proposal(self):
        self.proposal.status = Proposal.Status.REJECTED
        self.proposal.save(update_fields=["status"])

        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 10,
                "contract_terms": "Terms",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

    # =====================================================
    # 4. OFFER DECISION TESTS
    # =====================================================

    def test_freelancer_can_accept_offer_and_create_contract(self):
        offer = self.create_offer()

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        offer.refresh_from_db()
        self.project.refresh_from_db()
        self.proposal.refresh_from_db()

        contract = Contract.objects.get(
            project=self.project
        )

        self.assertEqual(
            offer.status,
            Offer.Status.ACCEPTED,
        )

        self.assertEqual(
            self.proposal.status,
            Proposal.Status.ACCEPTED,
        )

        self.assertEqual(
            self.project.status,
            Project.Status.IN_PROGRESS,
        )

        self.assertEqual(
            contract.status,
            Contract.Status.ACTIVE,
        )

        self.assertEqual(
            contract.offer_id,
            offer.offer_id,
        )

        self.assertEqual(
            contract.price,
            offer.amount,
        )

        self.assertEqual(
            contract.end_date,
            contract.start_date + timedelta(
                days=offer.estimated_days
            ),
        )

        # نسخه اولیه با ایجاد Offer از سمت کلاینت تأیید شده است.
        # بنابراین امضای صریح کلاینت در این نسخه ثبت نمی‌شود.
        self.assertIsNone(contract.client_signed_at)

        self.assertIsNotNone(
            contract.freelancer_signed_at
        )

    def test_freelancer_can_reject_offer(self):
        offer = self.create_offer()

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "reject"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        offer.refresh_from_db()

        self.assertEqual(
            offer.status,
            Offer.Status.REJECTED,
        )

        self.assertIsNotNone(
            offer.responded_at
        )

        self.assertFalse(
            Contract.objects.filter(
                offer=offer
            ).exists()
        )

    def test_outsider_cannot_decide_offer(self):
        offer = self.create_offer()

        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_offer_cannot_be_decided_twice(self):
        offer = self.create_offer()

        self.authenticate(self.freelancer_user)

        first_response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "reject"
            },
            format="json",
        )

        second_response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_409_CONFLICT,
        )

    def test_invalid_offer_decision_action(self):
        offer = self.create_offer()

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "cancel"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_offer_acceptance_rejects_other_pending_proposals(self):
        offer = self.create_offer()

        other_user = self.create_user(
            "other_freelancer"
        )

        other_profile = self.create_freelancer(
            other_user
        )

        other_proposal = self.create_proposal(
            project=self.project,
            freelancer=other_profile,
        )

        other_offer = self.create_offer(
            proposal=other_proposal,
            freelancer_user=other_user,
        )

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        other_proposal.refresh_from_db()
        other_offer.refresh_from_db()

        self.assertEqual(
            other_proposal.status,
            Proposal.Status.REJECTED,
        )

        self.assertEqual(
            other_offer.status,
            Offer.Status.EXPIRED,
        )

    def test_reject_offer_is_allowed_after_project_closure(self):
        offer = self.create_offer()

        self.project.status = Project.Status.COMPLETED
        self.project.save(update_fields=["status"])

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "reject"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        offer.refresh_from_db()

        self.assertEqual(
            offer.status,
            Offer.Status.REJECTED,
        )

    # =====================================================
    # 5. MY OFFERS TESTS
    # =====================================================

    def test_freelancer_can_list_own_offers(self):
        self.create_offer()

        self.authenticate(self.freelancer_user)

        response = self.api.get(
            reverse("my-offers")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

    def test_client_cannot_access_freelancer_offers(self):
        self.authenticate(self.client_user)

        response = self.api.get(
            reverse("my-offers")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_client_can_list_sent_offers(self):
        self.create_offer()

        self.authenticate(self.client_user)

        response = self.api.get(
            reverse("my-sent-offers")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

    # =====================================================
    # 6. CONTRACT TESTS
    # =====================================================

    def test_my_contracts_is_empty_before_hiring(self):
        self.authenticate(self.client_user)

        response = self.api.get(
            reverse("my-contracts")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            0,
        )

    def test_client_can_list_created_contract(self):
        offer = self.create_offer()

        Contract.objects.create(
            project=self.project,
            proposal=self.proposal,
            offer=offer,
            pricing_type=offer.pricing_type,
            price=offer.amount,
            start_date=timezone.localdate(),
            end_date=(
                timezone.localdate() + timedelta(days=10)
            ),
            status=Contract.Status.ACTIVE,
            contract_terms=offer.contract_terms,
        )

        self.authenticate(self.client_user)

        response = self.api.get(
            reverse("my-contracts")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

    def test_freelancer_can_list_created_contract(self):
        offer = self.create_offer()

        Contract.objects.create(
            project=self.project,
            proposal=self.proposal,
            offer=offer,
            pricing_type=offer.pricing_type,
            price=offer.amount,
            start_date=timezone.localdate(),
            end_date=(
                timezone.localdate() + timedelta(days=10)
            ),
            status=Contract.Status.ACTIVE,
            contract_terms=offer.contract_terms,
        )

        self.authenticate(self.freelancer_user)

        response = self.api.get(
            reverse("my-contracts")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

    # =====================================================
    # 7. CONTRACT VERSIONING AND REVISION REQUEST TESTS
    # =====================================================

    def test_offer_creation_creates_first_contract_version(self):
        self.authenticate(self.client_user)

        response = self.api.post(
            self.create_offer_url(),
            {
                "amount": "300.00",
                "estimated_days": 10,
                "contract_terms": "Initial contract terms.",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        offer = Offer.objects.get(
            proposal=self.proposal
        )

        version = ContractVersion.objects.get(
            offer=offer,
            version_number=1,
        )

        self.assertTrue(version.is_current)

        self.assertEqual(
            version.amount,
            offer.amount,
        )

        self.assertEqual(
            version.contract_terms,
            offer.contract_terms,
        )

        self.assertIsNone(
            version.client_signed_at
        )

        self.assertIsNone(
            version.freelancer_signed_at
        )

    def test_freelancer_can_request_contract_revision(self):
        offer = self.create_offer()

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.revision_requests_url(offer),
            {
                "requested_changes": (
                    "لطفاً محدوده پشتیبانی پس از تحویل مشخص شود."
                )
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            response.data["status"],
            ContractChangeRequest.Status.PENDING,
        )

        self.assertEqual(
            ContractChangeRequest.objects.filter(
                offer=offer
            ).count(),
            1,
        )

    def test_client_can_reject_revision_and_freelancer_can_accept_original(self):
        offer = self.create_offer()

        change_request = ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=ContractVersion.objects.get(
                offer=offer,
                is_current=True,
            ),
            requested_by=self.freelancer_user,
            requested_changes="درخواست تغییر شرایط پرداخت",
        )

        self.authenticate(self.client_user)

        reject_response = self.api.post(
            self.revision_decision_url(
                offer,
                change_request,
            ),
            {
                "action": "reject",
                "response_note": (
                    "شرایط اولیه مطابق توافق پروژه است."
                ),
            },
            format="json",
        )

        self.assertEqual(
            reject_response.status_code,
            status.HTTP_200_OK,
        )

        change_request.refresh_from_db()

        self.assertEqual(
            change_request.status,
            ContractChangeRequest.Status.REJECTED,
        )

        self.authenticate(self.freelancer_user)

        accept_response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            accept_response.status_code,
            status.HTTP_201_CREATED,
        )

        contract = Contract.objects.get(
            offer=offer
        )

        self.assertEqual(
            contract.version.version_number,
            1,
        )

        self.assertIsNone(
            contract.client_signed_at
        )

        self.assertIsNotNone(
            contract.freelancer_signed_at
        )

    def test_client_can_accept_revision_and_freelancer_signs_latest_version(self):
        offer = self.create_offer()

        original_version = ContractVersion.objects.get(
            offer=offer,
            is_current=True,
        )

        change_request = ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=original_version,
            requested_by=self.freelancer_user,
            requested_changes=(
                "مبلغ و شرح قرارداد نیاز به اصلاح دارد."
            ),
        )

        self.authenticate(self.client_user)

        revision_response = self.api.post(
            self.revision_decision_url(
                offer,
                change_request,
            ),
            {
                "action": "accept",
                "revised_contract_terms": (
                    "نسخه اصلاح‌شده شرایط قرارداد."
                ),
                "amount": "350.00",
                "estimated_days": 12,
                "response_note": "اصلاحات مورد توافق اعمال شد.",
            },
            format="json",
        )

        self.assertEqual(
            revision_response.status_code,
            status.HTTP_200_OK,
        )

        original_version.refresh_from_db()

        new_version = ContractVersion.objects.get(
            offer=offer,
            version_number=2,
        )

        change_request.refresh_from_db()

        self.assertFalse(
            original_version.is_current
        )

        self.assertTrue(
            new_version.is_current
        )

        self.assertEqual(
            change_request.status,
            ContractChangeRequest.Status.ACCEPTED,
        )

        self.assertIsNotNone(
            new_version.client_signed_at
        )

        self.assertIsNone(
            new_version.freelancer_signed_at
        )

        self.assertFalse(
            Contract.objects.filter(
                offer=offer
            ).exists()
        )

        self.authenticate(self.freelancer_user)

        sign_response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            sign_response.status_code,
            status.HTTP_201_CREATED,
        )

        contract = Contract.objects.get(
            offer=offer
        )

        self.assertEqual(
            contract.version_id,
            new_version.version_id,
        )

        self.assertEqual(
            contract.price,
            Decimal("350.00"),
        )

        self.assertEqual(
            contract.contract_terms,
            "نسخه اصلاح‌شده شرایط قرارداد.",
        )

        self.assertIsNotNone(
            contract.client_signed_at
        )

        self.assertIsNotNone(
            contract.freelancer_signed_at
        )

    def test_offer_cannot_be_accepted_while_revision_request_is_pending(self):
        offer = self.create_offer()

        ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=ContractVersion.objects.get(
                offer=offer,
                is_current=True,
            ),
            requested_by=self.freelancer_user,
            requested_changes="درخواست اصلاح",
        )

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "accept"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )

        self.assertFalse(
            Contract.objects.filter(
                offer=offer
            ).exists()
        )

    def test_outsider_cannot_read_revision_requests(self):
        offer = self.create_offer()

        self.authenticate(self.outsider_user)

        response = self.api.get(
            self.revision_requests_url(offer)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_client_cannot_submit_revision_request(self):
        offer = self.create_offer()

        self.authenticate(self.client_user)

        response = self.api.post(
            self.revision_requests_url(offer),
            {
                "requested_changes": "درخواست تغییر"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_only_offer_client_can_decide_revision(self):
        offer = self.create_offer()

        change_request = ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=ContractVersion.objects.get(
                offer=offer,
                is_current=True,
            ),
            requested_by=self.freelancer_user,
            requested_changes="درخواست اصلاح",
        )

        self.authenticate(self.outsider_user)

        response = self.api.post(
            self.revision_decision_url(
                offer,
                change_request,
            ),
            {
                "action": "reject"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_rejecting_offer_cancels_pending_revision_request(self):
        offer = self.create_offer()

        change_request = ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=ContractVersion.objects.get(
                offer=offer,
                is_current=True,
            ),
            requested_by=self.freelancer_user,
            requested_changes="درخواست اصلاح",
        )

        self.authenticate(self.freelancer_user)

        response = self.api.post(
            self.offer_decision_url(offer),
            {
                "action": "reject"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        change_request.refresh_from_db()

        self.assertEqual(
            change_request.status,
            ContractChangeRequest.Status.CANCELLED,
        )

    def test_revision_history_keeps_previous_versions(self):
        offer = self.create_offer()

        first_version = ContractVersion.objects.get(
            offer=offer,
            is_current=True,
        )

        request_one = ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=first_version,
            requested_by=self.freelancer_user,
            requested_changes="اصلاح اول",
        )

        self.authenticate(self.client_user)

        first_decision = self.api.post(
            self.revision_decision_url(
                offer,
                request_one,
            ),
            {
                "action": "accept",
                "revised_contract_terms": "نسخه دوم",
            },
            format="json",
        )

        self.assertEqual(
            first_decision.status_code,
            status.HTTP_200_OK,
        )

        second_version = ContractVersion.objects.get(
            offer=offer,
            is_current=True,
        )

        request_two = ContractChangeRequest.objects.create(
            offer=offer,
            based_on_version=second_version,
            requested_by=self.freelancer_user,
            requested_changes="اصلاح دوم",
        )

        second_decision = self.api.post(
            self.revision_decision_url(
                offer,
                request_two,
            ),
            {
                "action": "accept",
                "revised_contract_terms": "نسخه سوم",
            },
            format="json",
        )

        self.assertEqual(
            second_decision.status_code,
            status.HTTP_200_OK,
        )

        versions = ContractVersion.objects.filter(
            offer=offer
        ).order_by("version_number")

        self.assertEqual(
            versions.count(),
            3,
        )

        self.assertEqual(
            list(
                versions.values_list(
                    "contract_terms",
                    flat=True,
                )
            ),
            [
                "Complete the project as agreed.",
                "نسخه دوم",
                "نسخه سوم",
            ],
        )

        self.assertEqual(
            list(
                versions.values_list(
                    "is_current",
                    flat=True,
                )
            ),
            [False, False, True],
        )

    # =====================================================
    # OFFER DETAIL TESTS
    # =====================================================

    def test_offer_participants_can_view_offer_detail(self):
        offer = self.create_offer()

        detail_url = reverse(
            "offer-detail",
            kwargs={"offer_id": offer.offer_id},
        )

        self.authenticate(self.freelancer_user)

        freelancer_response = self.api.get(
            detail_url
        )

        self.assertEqual(
            freelancer_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(
                freelancer_response.data["contract_versions"]
            ),
            1,
        )

        self.authenticate(self.client_user)

        client_response = self.api.get(
            detail_url
        )

        self.assertEqual(
            client_response.status_code,
            status.HTTP_200_OK,
        )

    def test_outsider_cannot_view_offer_detail(self):
        offer = self.create_offer()

        self.authenticate(self.outsider_user)

        response = self.api.get(
            reverse(
                "offer-detail",
                kwargs={"offer_id": offer.offer_id},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )