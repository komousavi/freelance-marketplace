from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from marketplace.models import Message, Project, Proposal
from marketplace.workspace_serializers import MessageReadSerializer


ACTIVE_MESSAGE_STATUSES = {
    Project.Status.IN_PROGRESS,
    Project.Status.SUBMITTED,
    Project.Status.REVISION_REQUESTED,
}


@database_sync_to_async
def get_workspace_access(project_id, user_id):

    project = Project.objects.filter(
        project_id=project_id
    ).select_related(
        "client__user"
    ).first()

    if project is None:
        return None, "پروژه موردنظر پیدا نشد."

    accepted_proposal = Proposal.objects.filter(
        project=project,
        status=Proposal.Status.ACCEPTED,
    ).select_related(
        "freelancer__user"
    ).first()

    if accepted_proposal is None:
        return None, "فضای کاری این پروژه در دسترس نیست."

    allowed_user_ids = {
        project.client.user_id,
        accepted_proposal.freelancer.user_id,
    }

    if user_id not in allowed_user_ids:
        return None, "شما اجازه دسترسی به فضای کاری این پروژه را ندارید."

    if project.status not in ACTIVE_MESSAGE_STATUSES:
        return None, "امکان ارسال پیام برای این پروژه وجود ندارد."

    return project, None


@database_sync_to_async
def save_message(project_id, user, message_text):

    message = Message.objects.create(
        project_id=project_id,
        sender=user,
        message_text=message_text,
    )

    message = Message.objects.select_related(
        "sender"
    ).get(
        message_id=message.message_id
    )

    return MessageReadSerializer(message).data


class ChatConsumer(AsyncJsonWebsocketConsumer):

    async def connect(self):

        user = self.scope.get("user")

        if (
            user is None
            or not getattr(user, "user_id", None)
        ):
            await self.close(code=4401)
            return

        try:
            project_id = int(
                self.scope["url_route"]["kwargs"]["project_id"]
            )
        except (KeyError, TypeError, ValueError):
            await self.close(code=4400)
            return

        _, error = await get_workspace_access(
            project_id,
            user.user_id,
        )

        if error:
            await self.close(code=4403)
            return

        self.project_id = project_id
        self.room_group_name = f"project_chat_{project_id}"

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name,
        )

        await self.accept()

    async def disconnect(self, close_code):

        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name,
            )

    async def receive_json(self, content, **kwargs):

        if not isinstance(content, dict):
            await self.send_json({
                "type": "error",
                "detail": "قالب پیام ارسالی معتبر نیست.",
            })
            return

        message_text = content.get("message_text")

        if not isinstance(message_text, str):
            await self.send_json({
                "type": "error",
                "detail": "متن پیام باید از نوع رشته باشد.",
            })
            return

        message_text = message_text.strip()

        if not message_text:
            await self.send_json({
                "type": "error",
                "detail": "متن پیام نمی‌تواند خالی باشد.",
            })
            return

        if len(message_text) > 10000:
            await self.send_json({
                "type": "error",
                "detail": "طول پیام نباید بیشتر از ۱۰۰۰۰ کاراکتر باشد.",
            })
            return

        user = self.scope["user"]

        _, error = await get_workspace_access(
            self.project_id,
            user.user_id,
        )

        if error:
            await self.send_json({
                "type": "error",
                "detail": error,
            })
            await self.close(code=4403)
            return

        message_data = await save_message(
            self.project_id,
            user,
            message_text,
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": message_data,
            },
        )

    async def chat_message(self, event):

        user = self.scope["user"]

        _, error = await get_workspace_access(
            self.project_id,
            user.user_id,
        )

        if error:
            await self.close(code=4403)
            return

        await self.send_json({
            "type": "message",
            "data": event["message"],
        })