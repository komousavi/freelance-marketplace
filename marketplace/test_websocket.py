
import hashlib
import uuid

from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.sessions.backends.db import SessionStore
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import User, ClientProfile, FreelancerProfile
from marketplace.models import Project, Proposal, Message
from config.asgi import application


class ProjectChatWebSocketTests(TransactionTestCase):

    def setUp(self):
        self.client_user = self.create_user("client")
        self.freelancer_user = self.create_user("freelancer")
        self.outsider_user = self.create_user("outsider")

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

        self.project = Project.objects.create(
            client=self.client_profile,
            title="Test Project",
            description="Project description",
            budget_min="100.00",
            budget_max="500.00",
            status=Project.Status.IN_PROGRESS,
            created_at=timezone.now(),
            updated_at=timezone.now(),
            deadline=None,
            pricing_type=Project.PricingType.FIXED,
        )

        Proposal.objects.create(
            project=self.project,
            freelancer=self.freelancer_profile,
            cover_letter="I can do this project.",
            proposed_price="250.00",
            proposed_hourly_price=None,
            status=Proposal.Status.ACCEPTED,
            estimated_days=7,
            submitted_at=timezone.now(),
        )

    def create_user(self, username):
        unique_id = uuid.uuid4().hex[:8]

        return User.objects.create(
            username=f"{username}_{unique_id}",
            email=f"{username}_{unique_id}@example.com",
            phonenumber=None,
            password_hash="test-password-hash",
            created_at=timezone.now(),
            account_status="Active",
            first_name=username.title(),
            last_name="Test",
        )

    def create_communicator(self, project, user=None):

        headers = []

        if user is not None:
            session = SessionStore()

            user.refresh_from_db()

            session["marketplace_user_id"] = user.user_id
            session["marketplace_password_version"] = (
                hashlib.sha256(
                    user.password_hash.encode("utf-8")
                ).hexdigest()
            )

            session.create()

            headers.append((
                b"cookie",
                f"sessionid={session.session_key}".encode(),
            ))

        return WebsocketCommunicator(
            application,
            f"/ws/projects/{project.project_id}/chat/",
            headers=headers,
        )

    def test_unauthenticated_user_cannot_connect(self):

        communicator = self.create_communicator(self.project)

        connected, _ = async_to_sync(communicator.connect)()

        self.assertFalse(connected)

    def test_outsider_cannot_connect(self):

        communicator = self.create_communicator(
            self.project,
            self.outsider_user,
        )

        connected, _ = async_to_sync(communicator.connect)()

        self.assertFalse(connected)

    async def test_client_can_connect_and_send_message(self):

        communicator = await database_sync_to_async(
            self.create_communicator
        )(
            self.project,
            self.client_user,
        )

        connected, connection_result = await communicator.connect()

        self.assertTrue(
            connected,
            f"WebSocket connection rejected. Result: {connection_result}"
        )

        try:
            await communicator.send_json_to({
                "message_text": "Hello freelancer",
            })

            response = await communicator.receive_json_from()

            self.assertEqual(response["type"], "message")
            self.assertEqual(
                response["data"]["message_text"],
                "Hello freelancer",
            )
            self.assertEqual(
                response["data"]["sender_user_id"],
                self.client_user.user_id,
            )

            message_exists = await database_sync_to_async(
                Message.objects.filter(
                    project=self.project,
                    sender=self.client_user,
                    message_text="Hello freelancer",
                ).exists
            )()

            self.assertTrue(message_exists)

        finally:
            await communicator.disconnect()

    async def test_both_members_receive_message(self):

        client_communicator = await database_sync_to_async(
            self.create_communicator
        )(
            self.project,
            self.client_user,
        )

        freelancer_communicator = await database_sync_to_async(
            self.create_communicator
        )(
            self.project,
            self.freelancer_user,
        )

        client_connected, _ = await client_communicator.connect()
        freelancer_connected, _ = await freelancer_communicator.connect()

        self.assertTrue(client_connected)
        self.assertTrue(freelancer_connected)

        try:
            await client_communicator.send_json_to({
                "message_text": "Hello freelancer",
            })

            client_response = await client_communicator.receive_json_from()
            freelancer_response = await freelancer_communicator.receive_json_from()

            self.assertEqual(client_response["type"], "message")
            self.assertEqual(freelancer_response["type"], "message")

            self.assertEqual(
                client_response["data"]["message_text"],
                "Hello freelancer",
            )

            self.assertEqual(
                freelancer_response["data"]["message_text"],
                "Hello freelancer",
            )

            self.assertEqual(
                client_response["data"]["message_id"],
                freelancer_response["data"]["message_id"],
            )

        finally:
            await client_communicator.disconnect()
            await freelancer_communicator.disconnect()
