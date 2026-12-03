from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import MarketplaceSessionAuthentication
from accounts.models import ClientProfile, FreelancerProfile
from accounts.permissions import (
    IsMarketplaceAuthenticated,
    IsNotAdmin,
    IsClient,
    IsFreelancer,
    has_role,
)
from marketplace.models import (
    Category,
    FreelancerSkill,
    Project,
    Proposal,
    Skill,
)
from marketplace.serializers import (
    CategorySerializer,
    ProfileUpdateSerializer,
    ProjectReadSerializer,
    ProjectWriteSerializer,
    ProposalCreateSerializer,
    ProposalListSerializer,
    ReceivedProposalSerializer,
    SkillSerializer,
)


class MarketplaceAPIView(APIView):
    authentication_classes = [MarketplaceSessionAuthentication]
    permission_classes = [IsMarketplaceAuthenticated]


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(CategorySerializer(Category.objects.all(), many=True).data)


class SkillListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(SkillSerializer(Skill.objects.all(), many=True).data)


class ProjectListCreateView(APIView):
    authentication_classes = [MarketplaceSessionAuthentication]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsMarketplaceAuthenticated(), IsClient(), IsNotAdmin()]

    def get(self, request):
        projects = Project.objects.filter(status=Project.Status.OPEN).select_related(
            "client__user"
        ).prefetch_related("categories", "skills")

        search_text = request.query_params.get("search", "").strip()
        if search_text:
            projects = projects.filter(
                Q(title__icontains=search_text)
                | Q(description__icontains=search_text)
            )

        category_id = request.query_params.get("category")
        if category_id:
            try:
                projects = projects.filter(categories__category_id=int(category_id))
            except (TypeError, ValueError):
                return Response(
                    {"category": "Category must be a valid numeric ID."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        projects = projects.distinct()
        if not projects.exists():
            return Response({"detail": "No projects found.", "results": []})

        return Response({"results": ProjectReadSerializer(projects, many=True).data})

    def post(self, request):
        serializer = ProjectWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        client_profile, _ = ClientProfile.objects.get_or_create(user_id=request.user.user_id)
        now = timezone.now()

        try:
            with transaction.atomic():
                project = serializer.save(
                    client=client_profile,
                    status=Project.Status.DRAFT,
                    created_at=now,
                    updated_at=now,
                )
        except IntegrityError:
            return Response(
                {"detail": "Project could not be saved because of a database constraint."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ProjectReadSerializer(project).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectDetailView(APIView):
    authentication_classes = [MarketplaceSessionAuthentication]
    permission_classes = [AllowAny]

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsMarketplaceAuthenticated(), IsClient(), IsNotAdmin()]
        return [AllowAny()]

    def get_object(self, project_id):
        return Project.objects.select_related("client__user").prefetch_related(
            "categories", "skills"
        ).filter(project_id=project_id).first()

    
    def get(self, request, project_id):
        project = self.get_object(project_id)

        if project is None:
            return Response(
                {"detail": "Project not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        owner_id = project.client.user_id
        is_owner = (
            getattr(request.user, "user_id", None) == owner_id
        )

        # Public users can only view Open projects.
        # Owners can also view their own non-Open projects.
        if project.status != Project.Status.OPEN and not is_owner:
            return Response(
                {"detail": "Project not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(ProjectReadSerializer(project).data)


    def patch(self, request, project_id):
        with transaction.atomic():
            project = Project.objects.select_for_update().select_related(
                "client__user"
            ).prefetch_related("categories", "skills").filter(
                project_id=project_id
            ).first()

            if project is None:
                return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
            if project.client.user_id != request.user.user_id:
                return Response({"detail": "You do not own this project."}, status=status.HTTP_403_FORBIDDEN)
            if project.status not in (Project.Status.DRAFT, Project.Status.OPEN):
                return Response({"detail": "This project can no longer be edited."}, status=status.HTTP_409_CONFLICT)

            serializer = ProjectWriteSerializer(
                project, data=request.data, partial=True
            )
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            project = serializer.save(updated_at=timezone.now())
            return Response(ProjectReadSerializer(project).data)


class PublishProjectView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsClient, IsNotAdmin]

    def post(self, request, project_id):
        with transaction.atomic():
            project = Project.objects.select_for_update().filter(
                project_id=project_id
            ).first()
            if project is None:
                return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
            if project.client.user_id != request.user.user_id:
                return Response({"detail": "You do not own this project."}, status=status.HTTP_403_FORBIDDEN)
            if project.status != Project.Status.DRAFT:
                return Response({"detail": "Only Draft projects can be published."}, status=status.HTTP_409_CONFLICT)

            errors = {}
            if not project.title.strip():
                errors["title"] = "Title is required."
            if not project.description.strip():
                errors["description"] = "Description is required."
            if not project.categories.exists():
                errors["categories"] = "Select at least one category."
            if not project.skills.exists():
                errors["skills"] = "Select at least one required skill."
            if project.pricing_type == Project.PricingType.FIXED:
                if project.budget_min is None or project.budget_max is None:
                    errors["budget"] = "Fixed-price projects require a minimum and maximum budget."
            elif project.budget_min is None:
                errors["budget_min"] = "An hourly rate is required."
            if project.budget_min is not None and project.budget_min <= 0:
                errors["budget_min"] = "Amount must be greater than zero."
            if project.budget_max is not None and project.budget_max <= 0:
                errors["budget_max"] = "Amount must be greater than zero."
            if project.budget_min is not None and project.budget_max is not None and project.budget_min > project.budget_max:
                errors["budget"] = "Maximum budget cannot be lower than minimum budget."

            if errors:
                return Response(errors, status=status.HTTP_400_BAD_REQUEST)

            project.status = Project.Status.OPEN
            project.updated_at = timezone.now()
            project.save(update_fields=["status", "updated_at"])

        return Response({"detail": "Project published successfully.", "status": project.status})


class MyProjectsView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsClient, IsNotAdmin]

    def get(self, request):
        projects = Project.objects.filter(
            client__user_id=request.user.user_id
        ).annotate(proposal_count=Count("proposals")).select_related(
            "client__user"
        ).prefetch_related("categories", "skills")
        return Response({"results": ProjectReadSerializer(projects, many=True).data})


class SubmitProposalView(MarketplaceAPIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsMarketplaceAuthenticated(), IsClient(), IsNotAdmin()]
        return [IsMarketplaceAuthenticated(), IsFreelancer(), IsNotAdmin()]

    def get(self, request, project_id):
        project = Project.objects.filter(project_id=project_id).first()
        if project is None:
            return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
        if project.client.user_id != request.user.user_id:
            return Response({"detail": "You do not own this project."}, status=status.HTTP_403_FORBIDDEN)
        proposals = Proposal.objects.filter(project=project).select_related(
            "freelancer__user"
        )
        return Response({"results": ReceivedProposalSerializer(proposals, many=True).data})

    def post(self, request, project_id):
        with transaction.atomic():
            project = Project.objects.select_for_update().filter(
                project_id=project_id
            ).first()
            if project is None:
                return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
            if project.status != Project.Status.OPEN:
                return Response({"detail": "Proposals can only be submitted to Open projects."}, status=status.HTTP_409_CONFLICT)
            if project.client.user_id == request.user.user_id:
                return Response({"detail": "You cannot submit a proposal to your own project."}, status=status.HTTP_403_FORBIDDEN)

            freelancer, _ = FreelancerProfile.objects.get_or_create(
                user_id=request.user.user_id
            )
            if Proposal.objects.filter(project=project, freelancer=freelancer).exists():
                return Response({"detail": "You have already submitted a proposal for this project."}, status=status.HTTP_409_CONFLICT)

            serializer = ProposalCreateSerializer(
                data=request.data,
                context={"project": project},
            )
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            try:
                proposal = Proposal.objects.create(
                    project=project,
                    freelancer=freelancer,
                    status=Proposal.Status.PENDING,
                    submitted_at=timezone.now(),
                    **serializer.validated_data,
                )
            except IntegrityError:
                return Response({"detail": "A proposal for this project already exists."}, status=status.HTTP_409_CONFLICT)

        return Response(
            {"detail": "Proposal submitted successfully.", "proposal_id": proposal.proposal_id, "status": proposal.status},
            status=status.HTTP_201_CREATED,
        )


class MyProposalsView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsFreelancer, IsNotAdmin]

    def get(self, request):
        proposals = Proposal.objects.filter(
            freelancer__user_id=request.user.user_id
        ).select_related("project")
        return Response({"results": ProposalListSerializer(proposals, many=True).data})


class WithdrawProposalView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsFreelancer, IsNotAdmin]

    def post(self, request, proposal_id):
        with transaction.atomic():
            proposal = Proposal.objects.select_for_update().filter(
                proposal_id=proposal_id,
                freelancer__user_id=request.user.user_id,
            ).first()
            if proposal is None:
                return Response({"detail": "Proposal not found."}, status=status.HTTP_404_NOT_FOUND)
            if proposal.status != Proposal.Status.PENDING:
                return Response({"detail": "Only Pending proposals can be withdrawn."}, status=status.HTTP_409_CONFLICT)
            proposal.status = Proposal.Status.WITHDRAWN
            proposal.save(update_fields=["status"])

        return Response({"detail": "Proposal withdrawn successfully.", "status": proposal.status})


class DecideProposalView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsClient, IsNotAdmin]

    def post(self, request, proposal_id):
        action = request.data.get("action")
        if action not in ("accept", "reject"):
            return Response({"action": "Action must be 'accept' or 'reject'."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            proposal_ref = Proposal.objects.filter(
                proposal_id=proposal_id
            ).values("project_id").first()
            if proposal_ref is None:
                return Response({"detail": "Proposal not found."}, status=status.HTTP_404_NOT_FOUND)

            # Lock the project first so two decisions for the same project
            # are serialized and cannot deadlock while rejecting other offers.
            project = Project.objects.select_for_update().get(
                project_id=proposal_ref["project_id"]
            )
            proposal = Proposal.objects.select_for_update().get(
                proposal_id=proposal_id
            )
            if project.client.user_id != request.user.user_id:
                return Response({"detail": "You do not own this project."}, status=status.HTTP_403_FORBIDDEN)
            if proposal.status != Proposal.Status.PENDING:
                return Response({"detail": "Only Pending proposals can be accepted or rejected."}, status=status.HTTP_409_CONFLICT)

            if action == "accept":
                if project.status != Project.Status.OPEN:
                    return Response({"detail": "This project is not Open."}, status=status.HTTP_409_CONFLICT)
                proposal.status = Proposal.Status.ACCEPTED
                proposal.save(update_fields=["status"])
                Proposal.objects.filter(
                    project=project,
                    status=Proposal.Status.PENDING,
                ).exclude(proposal_id=proposal.proposal_id).update(
                    status=Proposal.Status.REJECTED
                )
                project.status = Project.Status.IN_PROGRESS
                project.updated_at = timezone.now()
                project.save(update_fields=["status", "updated_at"])
            else:
                proposal.status = Proposal.Status.REJECTED
                proposal.save(update_fields=["status"])

        return Response({"detail": f"Proposal {action}ed successfully.", "proposal_status": proposal.status, "project_status": project.status})


class UserProfileView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsNotAdmin]

    def get(self, request):
        user = request.user
        is_client = has_role(user, "Client")
        is_freelancer = has_role(user, "Freelancer")

        if not is_client and not is_freelancer:
            return Response(
                {"detail": "Your account does not have a supported marketplace role."},
                status=status.HTTP_403_FORBIDDEN,
            )

        client = ClientProfile.objects.filter(user_id=user.user_id).first()
        freelancer = FreelancerProfile.objects.filter(user_id=user.user_id).first()

        skill_ids = []
        if is_freelancer and freelancer is not None:
            skill_ids = list(
                FreelancerSkill.objects.filter(freelancer=freelancer)
                .values_list("skill_id", flat=True)
            )

        return Response({
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": "client" if is_client else "freelancer",
            "headline": freelancer.headline if freelancer else None,
            "bio": freelancer.bio if freelancer else None,
            "skills": skill_ids,
            "company_name": client.company_name if client else None,
            "company_description": client.description if client else None,
        })

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            data=request.data,
            partial=True,
            context={"user": request.user},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        user = request.user

        if any(field in data for field in ("headline", "bio", "skills")):
            if not FreelancerProfile.objects.filter(user_id=user.user_id).exists():
                return Response(
                    {"detail": "Freelancer profile was not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        if any(field in data for field in ("company_name", "company_description")):
            if not ClientProfile.objects.filter(user_id=user.user_id).exists():
                return Response(
                    {"detail": "Client profile was not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        with transaction.atomic():
            user_fields = ("first_name", "last_name", "email")
            changed_user_fields = [
                field for field in user_fields if field in data
            ]
            if changed_user_fields:
                for field in changed_user_fields:
                    setattr(user, field, data[field])
                user.last_updated_at = timezone.now()
                user.save(update_fields=changed_user_fields + ["last_updated_at"])

            if any(field in data for field in ("headline", "bio", "skills")):
                freelancer = FreelancerProfile.objects.get(user_id=user.user_id)

                freelancer_fields = [
                    field for field in ("headline", "bio") if field in data
                ]
                for field in freelancer_fields:
                    setattr(freelancer, field, data[field])
                if freelancer_fields:
                    freelancer.save(update_fields=freelancer_fields)

                if "skills" in data:
                    skill_ids = data["skills"]
                    FreelancerSkill.objects.filter(
                        freelancer=freelancer
                    ).delete()
                    FreelancerSkill.objects.bulk_create([
                        FreelancerSkill(
                            freelancer=freelancer,
                            skill_id=skill_id,
                            proficiency_level=FreelancerSkill.Proficiency.INTERMEDIATE,
                        )
                        for skill_id in skill_ids
                    ])

            if any(field in data for field in ("company_name", "company_description")):
                client = ClientProfile.objects.get(user_id=user.user_id)

                if "company_name" in data:
                    client.company_name = data["company_name"]
                if "company_description" in data:
                    client.description = data["company_description"]

                update_fields = []
                if "company_name" in data:
                    update_fields.append("company_name")
                if "company_description" in data:
                    update_fields.append("description")
                client.save(update_fields=update_fields)

        return self.get(request)
