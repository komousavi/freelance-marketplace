
from django.db import IntegrityError, transaction
from django.utils import timezone

from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import MarketplaceSessionAuthentication
from accounts.permissions import (
    IsMarketplaceAuthenticated,
    IsNotAdmin,
)

from marketplace.models import (
    Message,
    Project,
    Proposal,
    Submission,
    Review,
)

from marketplace.workspace_serializers import (
    MessageCreateSerializer,
    MessageReadSerializer,
    SubmissionCreateSerializer,
    SubmissionReadSerializer,
    SubmissionDecisionSerializer,
    ReviewCreateSerializer,
    ReviewReadSerializer,
)


# =====================================================
# WORKSPACE HELPERS
# =====================================================

def get_workspace(project_id, lock=False):

    projects = Project.objects.select_related(
        "client__user"
    )

    if lock:
        projects = projects.select_for_update()

    project = projects.filter(
        project_id=project_id
    ).first()

    if project is None:
        return None, None, Response(
            {"detail": "Project not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    accepted_proposal = Proposal.objects.select_related(
        "freelancer__user"
    ).filter(
        project=project,
        status=Proposal.Status.ACCEPTED,
    ).first()

    if accepted_proposal is None:
        return None, None, Response(
            {
                "detail": (
                    "Workspace is available only after "
                    "a proposal has been accepted."
                )
            },
            status=status.HTTP_409_CONFLICT,
        )

    return project, accepted_proposal, None


def is_workspace_member(request, project, accepted_proposal):

    user_id = getattr(request.user, "user_id", None)

    client_user_id = project.client.user_id

    freelancer_user_id = accepted_proposal.freelancer.user_id

    return user_id in (
        client_user_id,
        freelancer_user_id,
    )


def workspace_access_denied():

    return Response(
        {
            "detail": (
                "You do not have access to this project's workspace."
            )
        },
        status=status.HTTP_403_FORBIDDEN,
    )


# =====================================================
# BASE WORKSPACE API VIEW
# =====================================================

class WorkspaceAPIView(APIView):

    authentication_classes = [
        MarketplaceSessionAuthentication,
    ]

    permission_classes = [
        IsMarketplaceAuthenticated,
        IsNotAdmin,
    ]


# =====================================================
# 1. MESSAGES API
# =====================================================

class ProjectMessagesView(WorkspaceAPIView):

    def get(self, request, project_id):

        project, accepted_proposal, error = get_workspace(
            project_id
        )

        if error:
            return error

        if not is_workspace_member(
            request,
            project,
            accepted_proposal,
        ):
            return workspace_access_denied()

        messages = Message.objects.filter(
            project=project
        ).select_related(
            "sender"
        ).order_by("sent_at")

        unread_count = messages.filter(
            read_at__isnull=True
        ).exclude(
            sender=request.user
        ).count()

        return Response({
            "results": MessageReadSerializer(
                messages,
                many=True,
            ).data,
            "unread_count": unread_count,
        })

    def post(self, request, project_id):

        serializer = MessageCreateSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        project, accepted_proposal, error = get_workspace(
            project_id
        )

        if error:
            return error

        if not is_workspace_member(
            request,
            project,
            accepted_proposal,
        ):
            return workspace_access_denied()

        active_statuses = [
            Project.Status.IN_PROGRESS,
            Project.Status.SUBMITTED,
            Project.Status.REVISION_REQUESTED,
        ]

        if project.status not in active_statuses:
            return Response(
                {
                    "detail": (
                        "Messages cannot be sent "
                        "for this project's current status."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        message = Message.objects.create(
            project=project,
            sender=request.user,
            message_text=serializer.validated_data["message_text"],
        )

        return Response(
            MessageReadSerializer(message).data,
            status=status.HTTP_201_CREATED,
        )


class MarkProjectMessagesReadView(WorkspaceAPIView):

    def post(self, request, project_id):

        project, accepted_proposal, error = get_workspace(
            project_id
        )

        if error:
            return error

        if not is_workspace_member(
            request,
            project,
            accepted_proposal,
        ):
            return workspace_access_denied()

        updated_count = Message.objects.filter(
            project=project,
            read_at__isnull=True,
        ).exclude(
            sender=request.user
        ).update(
            read_at=timezone.now()
        )

        return Response({
            "detail": "Messages marked as read.",
            "updated_count": updated_count,
        })


# =====================================================
# 2. SUBMISSIONS API
# =====================================================

class ProjectSubmissionsView(WorkspaceAPIView):

    def get(self, request, project_id):

        project, accepted_proposal, error = get_workspace(
            project_id
        )

        if error:
            return error

        if not is_workspace_member(
            request,
            project,
            accepted_proposal,
        ):
            return workspace_access_denied()

        submissions = Submission.objects.filter(
            project=project
        ).select_related(
            "submitted_by__user",
            "reviewed_by",
        ).order_by(
            "version_number"
        )

        return Response({
            "results": SubmissionReadSerializer(
                submissions,
                many=True,
            ).data
        })

    def post(self, request, project_id):

        serializer = SubmissionCreateSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():

                project, accepted_proposal, error = get_workspace(
                    project_id,
                    lock=True,
                )

                if error:
                    return error

                if not is_workspace_member(
                    request,
                    project,
                    accepted_proposal,
                ):
                    return workspace_access_denied()

                selected_freelancer = accepted_proposal.freelancer

                if (
                    selected_freelancer.user_id
                    != request.user.user_id
                ):
                    return Response(
                        {
                            "detail": (
                                "Only the selected freelancer "
                                "can submit project work."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

                latest_submission = Submission.objects.select_for_update().filter(
                    project=project
                ).order_by(
                    "-version_number"
                ).first()

                if project.status == Project.Status.IN_PROGRESS:

                    if latest_submission is not None:
                        return Response(
                            {
                                "detail": (
                                    "A submission already exists. "
                                    "Wait for the employer's decision."
                                )
                            },
                            status=status.HTTP_409_CONFLICT,
                        )

                    version_number = 1

                elif project.status == Project.Status.REVISION_REQUESTED:

                    if (
                        latest_submission is None
                        or latest_submission.status
                        != Submission.Status.REVISION_REQUESTED
                    ):
                        return Response(
                            {
                                "detail": (
                                    "The previous submission "
                                    "is not awaiting revision."
                                )
                            },
                            status=status.HTTP_409_CONFLICT,
                        )

                    version_number = (
                        latest_submission.version_number + 1
                    )

                else:
                    return Response(
                        {
                            "detail": (
                                "Submission is not allowed "
                                "for this project's current status."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                submission = Submission.objects.create(
                    project=project,
                    submitted_by=selected_freelancer,
                    version_number=version_number,
                    **serializer.validated_data,
                )

                project.status = Project.Status.SUBMITTED
                project.updated_at = timezone.now()

                project.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "Submission could not be saved "
                        "because of a database constraint."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            SubmissionReadSerializer(submission).data,
            status=status.HTTP_201_CREATED,
        )


# =====================================================
# EMPLOYER SUBMISSION DECISION API
# =====================================================

class SubmissionDecisionView(WorkspaceAPIView):

    def post(self, request, submission_id):

        serializer = SubmissionDecisionSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        submission_ref = Submission.objects.filter(
            submission_id=submission_id
        ).values(
            "project_id"
        ).first()

        if submission_ref is None:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            with transaction.atomic():

                project, accepted_proposal, error = get_workspace(
                    submission_ref["project_id"],
                    lock=True,
                )

                if error:
                    return error

                submission = Submission.objects.select_for_update().filter(
                    submission_id=submission_id,
                    project=project,
                ).first()

                if submission is None:
                    return Response(
                        {"detail": "Submission not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                if (
                    project.client.user_id
                    != request.user.user_id
                ):
                    return Response(
                        {
                            "detail": (
                                "Only the employer who owns "
                                "this project can review submissions."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

                latest_submission = Submission.objects.filter(
                    project=project
                ).order_by(
                    "-version_number"
                ).first()

                if (
                    latest_submission is None
                    or latest_submission.submission_id
                    != submission.submission_id
                ):
                    return Response(
                        {
                            "detail": (
                                "Only the latest submission "
                                "can be reviewed."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                if (
                    project.status != Project.Status.SUBMITTED
                    or submission.status
                    != Submission.Status.SUBMITTED
                ):
                    return Response(
                        {
                            "detail": (
                                "Only Submitted work "
                                "can be reviewed."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                action = serializer.validated_data["action"]

                feedback = serializer.validated_data.get(
                    "feedback",
                    "",
                )

                submission.reviewed_by = request.user
                submission.reviewed_at = timezone.now()
                submission.review_feedback = feedback

                if action == "approve":

                    submission.status = Submission.Status.APPROVED
                    project.status = Project.Status.COMPLETED

                else:

                    submission.status = (
                        Submission.Status.REVISION_REQUESTED
                    )

                    project.status = (
                        Project.Status.REVISION_REQUESTED
                    )

                project.updated_at = timezone.now()

                submission.save(
                    update_fields=[
                        "status",
                        "reviewed_by",
                        "reviewed_at",
                        "review_feedback",
                    ]
                )

                project.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "The decision could not be saved "
                        "because of a database constraint."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response({
            "detail": (
                "Submission approved successfully."
                if action == "approve"
                else "Revision requested successfully."
            ),
            "submission": SubmissionReadSerializer(
                submission
            ).data,
            "project_status": project.status,
        })


# =====================================================
# 3. REVIEWS API
# =====================================================

class ProjectReviewsView(WorkspaceAPIView):

    def get(self, request, project_id):

        project, accepted_proposal, error = get_workspace(
            project_id
        )

        if error:
            return error

        if not is_workspace_member(
            request,
            project,
            accepted_proposal,
        ):
            return workspace_access_denied()

        reviews = Review.objects.filter(
            project=project
        ).select_related(
            "reviewer",
            "reviewee",
        ).order_by(
            "-created_at"
        )

        return Response({
            "results": ReviewReadSerializer(
                reviews,
                many=True,
            ).data
        })

    def post(self, request, project_id):

        serializer = ReviewCreateSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        project, accepted_proposal, error = get_workspace(
            project_id
        )

        if error:
            return error

        if not is_workspace_member(
            request,
            project,
            accepted_proposal,
        ):
            return workspace_access_denied()

        if project.status != Project.Status.COMPLETED:
            return Response(
                {
                    "detail": (
                        "Reviews can only be submitted "
                        "after project completion."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        if project.client.user_id == request.user.user_id:

            reviewee = accepted_proposal.freelancer.user

        elif (
            accepted_proposal.freelancer.user_id
            == request.user.user_id
        ):

            reviewee = project.client.user

        else:
            return workspace_access_denied()

        try:
            with transaction.atomic():

                review = Review.objects.create(
                    project=project,
                    reviewer=request.user,
                    reviewee=reviewee,
                    **serializer.validated_data,
                )

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "You have already reviewed "
                        "this project."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            ReviewReadSerializer(review).data,
            status=status.HTTP_201_CREATED,
        )
