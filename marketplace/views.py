from django.db import IntegrityError, transaction
from django.db.models import (
    Avg,
    Count,
    Q,
    Case,
    When,
    Value,
    IntegerField,
)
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
    get_active_role,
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
                    {"category": "شناسه دسته‌بندی باید یک عدد معتبر باشد."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        projects = projects.distinct()
        if not projects.exists():
            return Response({
                "detail": "هیچ پروژه‌ای پیدا نشد.",
                "results": []
            })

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
                {"detail": "ذخیره پروژه به دلیل محدودیت‌های پایگاه داده امکان‌پذیر نیست."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ProjectReadSerializer(project).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectAutocompleteView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        search_text = request.query_params.get("search", "").strip()

        if len(search_text) < 2:
            return Response({"results": []})

        if len(search_text) > 100:
            return Response(
                {"detail": "عبارت جست‌وجو نباید بیشتر از ۱۰۰ کاراکتر باشد."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        projects = Project.objects.filter(
            status=Project.Status.OPEN
        ).filter(
            Q(title__icontains=search_text)
            | Q(description__icontains=search_text)
        ).annotate(
            title_priority=Case(
                When(
                    title__istartswith=search_text,
                    then=Value(0),
                ),
                default=Value(1),
                output_field=IntegerField(),
            )
        ).order_by(
            "title_priority",
            "title",
        )[:10]

        results = [
            {
                "project_id": project.project_id,
                "title": project.title,
                "description": (project.description or "")[:160],
            }
            for project in projects
        ]

        return Response({"results": results})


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
                {"detail": "پروژه موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND
            )

        owner_id = project.client.user_id
        is_owner = (
            getattr(request.user, "user_id", None) == owner_id
        )

        authenticated_user_id = getattr(request.user, "user_id", None)
        has_proposal = (
            authenticated_user_id is not None
            and Proposal.objects.filter(
                project=project,
                freelancer__user_id=authenticated_user_id,
            ).exists()
        )

        if project.status != Project.Status.OPEN and not is_owner and not has_proposal:
            return Response(
                {"detail": "پروژه موردنظر پیدا نشد."},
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
                return Response(
                    {"detail": "پروژه موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND
                )

            if project.client.user_id != request.user.user_id:
                return Response(
                    {"detail": "شما مالک این پروژه نیستید."},
                    status=status.HTTP_403_FORBIDDEN
                )

            if project.status not in (Project.Status.DRAFT, Project.Status.OPEN):
                return Response(
                    {"detail": "این پروژه دیگر قابل ویرایش نیست."},
                    status=status.HTTP_409_CONFLICT
                )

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
                return Response(
                    {"detail": "پروژه موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND
                )

            if project.client.user_id != request.user.user_id:
                return Response(
                    {"detail": "شما مالک این پروژه نیستید."},
                    status=status.HTTP_403_FORBIDDEN
                )

            if project.status != Project.Status.DRAFT:
                return Response(
                    {"detail": "فقط پروژه‌های پیش‌نویس قابل انتشار هستند."},
                    status=status.HTTP_409_CONFLICT
                )

            errors = {}

            if not project.title.strip():
                errors["title"] = "وارد کردن عنوان الزامی است."

            if not project.description.strip():
                errors["description"] = "وارد کردن توضیحات الزامی است."

            if not project.categories.exists():
                errors["categories"] = "حداقل یک دسته‌بندی انتخاب کنید."

            if not project.skills.exists():
                errors["skills"] = "حداقل یک مهارت موردنیاز انتخاب کنید."

            if project.pricing_type == Project.PricingType.FIXED:
                if project.budget_min is None or project.budget_max is None:
                    errors["budget"] = (
                        "برای پروژه با قیمت ثابت، تعیین حداقل و حداکثر بودجه الزامی است."
                    )

            elif project.budget_min is None:
                errors["budget_min"] = "وارد کردن نرخ ساعتی الزامی است."

            if project.budget_min is not None and project.budget_min <= 0:
                errors["budget_min"] = "مبلغ باید بیشتر از صفر باشد."

            if project.budget_max is not None and project.budget_max <= 0:
                errors["budget_max"] = "مبلغ باید بیشتر از صفر باشد."

            if (
                project.budget_min is not None
                and project.budget_max is not None
                and project.budget_min > project.budget_max
            ):
                errors["budget"] = (
                    "حداکثر بودجه نمی‌تواند کمتر از حداقل بودجه باشد."
                )

            if errors:
                return Response(errors, status=status.HTTP_400_BAD_REQUEST)

            project.status = Project.Status.OPEN
            project.updated_at = timezone.now()
            project.save(update_fields=["status", "updated_at"])

        return Response({
            "detail": "پروژه با موفقیت منتشر شد.",
            "status": project.status
        })


class MyProjectsView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsClient, IsNotAdmin]

    def get(self, request):
        projects = Project.objects.filter(
            client__user_id=request.user.user_id
        ).annotate(proposal_count=Count("proposals")).select_related(
            "client__user"
        ).prefetch_related("categories", "skills")

        return Response({
            "results": ProjectReadSerializer(projects, many=True).data
        })


class SubmitProposalView(MarketplaceAPIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsMarketplaceAuthenticated(), IsClient(), IsNotAdmin()]
        return [IsMarketplaceAuthenticated(), IsFreelancer(), IsNotAdmin()]

    def get(self, request, project_id):
        project = Project.objects.filter(project_id=project_id).first()

        if project is None:
            return Response(
                {"detail": "پروژه موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND
            )

        if project.client.user_id != request.user.user_id:
            return Response(
                {"detail": "شما مالک این پروژه نیستید."},
                status=status.HTTP_403_FORBIDDEN
            )

        proposals = Proposal.objects.filter(project=project).select_related(
            "freelancer__user"
        )

        return Response({
            "results": ReceivedProposalSerializer(proposals, many=True).data
        })

    def post(self, request, project_id):
        with transaction.atomic():
            project = Project.objects.select_for_update().filter(
                project_id=project_id
            ).first()

            if project is None:
                return Response(
                    {"detail": "پروژه موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND
                )

            if project.status != Project.Status.OPEN:
                return Response(
                    {"detail": "فقط برای پروژه‌های منتشرشده می‌توان پیشنهاد ارسال کرد."},
                    status=status.HTTP_409_CONFLICT
                )

            if project.client.user_id == request.user.user_id:
                return Response(
                    {"detail": "نمی‌توانید برای پروژه خودتان پیشنهاد ارسال کنید."},
                    status=status.HTTP_403_FORBIDDEN
                )

            freelancer, _ = FreelancerProfile.objects.get_or_create(
                user_id=request.user.user_id
            )

            if Proposal.objects.filter(project=project, freelancer=freelancer).exists():
                return Response(
                    {"detail": "شما قبلاً برای این پروژه پیشنهاد ارسال کرده‌اید."},
                    status=status.HTTP_409_CONFLICT
                )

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
                return Response(
                    {"detail": "برای این پروژه قبلاً پیشنهاد ثبت شده است."},
                    status=status.HTTP_409_CONFLICT
                )

        return Response(
            {
                "detail": "پیشنهاد با موفقیت ارسال شد.",
                "proposal_id": proposal.proposal_id,
                "status": proposal.status
            },
            status=status.HTTP_201_CREATED,
        )


class MyProposalsView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsFreelancer, IsNotAdmin]

    def get(self, request):
        proposals = Proposal.objects.filter(
            freelancer__user_id=request.user.user_id
        ).select_related("project")

        return Response({
            "results": ProposalListSerializer(proposals, many=True).data
        })


class WithdrawProposalView(MarketplaceAPIView):

    permission_classes = [
        IsMarketplaceAuthenticated,
        IsFreelancer,
        IsNotAdmin,
    ]

    def post(self, request, proposal_id):

        from hiring.models import Offer

        proposal_ref = Proposal.objects.filter(
            proposal_id=proposal_id,
            freelancer__user_id=request.user.user_id,
        ).values(
            "project_id"
        ).first()

        if proposal_ref is None:
            return Response(
                {"detail": "پیشنهاد موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():

            # ترتیب قفل‌گذاری با فرآیند پذیرش Offer هماهنگ است.
            project = Project.objects.select_for_update().filter(
                project_id=proposal_ref["project_id"]
            ).first()

            if project is None:
                return Response(
                    {"detail": "پروژه موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            proposal = Proposal.objects.select_for_update().filter(
                proposal_id=proposal_id,
                freelancer__user_id=request.user.user_id,
            ).first()

            if proposal is None:
                return Response(
                    {"detail": "پیشنهاد موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if proposal.status != Proposal.Status.PENDING:
                return Response(
                    {
                        "detail": (
                            "فقط پیشنهادهای در انتظار بررسی "
                            "قابل لغو هستند."
                        )
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            now = timezone.now()

            proposal.status = Proposal.Status.WITHDRAWN

            proposal.save(
                update_fields=["status"]
            )

            Offer.objects.filter(
                proposal=proposal,
                status=Offer.Status.PENDING,
            ).update(
                status=Offer.Status.EXPIRED,
                responded_at=now,
            )

        return Response(
            {
                "detail": "پیشنهاد با موفقیت لغو شد.",
                "status": proposal.status,
            },
            status=status.HTTP_200_OK,
        )


class DecideProposalView(MarketplaceAPIView):

    permission_classes = [
        IsMarketplaceAuthenticated,
        IsClient,
        IsNotAdmin,
    ]

    def post(self, request, proposal_id):

        action = request.data.get("action")

        if action not in ("accept", "reject"):
            return Response(
                {
                    "action": (
                        "عملیات باید پذیرش یا رد پیشنهاد باشد."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # پذیرش مستقیم Proposal غیرفعال است.
        # استخدام فقط از مسیر Offer انجام می‌شود.
        if action == "accept":
            return Response(
                {
                    "detail": (
                        "پذیرش مستقیم پیشنهاد غیرفعال است. "
                        "ابتدا برای فریلنسر Offer ارسال کنید "
                        "تا پس از پذیرش آن قرارداد ایجاد شود."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        from hiring.models import Offer

        with transaction.atomic():

            proposal_ref = Proposal.objects.filter(
                proposal_id=proposal_id
            ).values(
                "project_id"
            ).first()

            if proposal_ref is None:
                return Response(
                    {"detail": "پیشنهاد موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            project = Project.objects.select_for_update().filter(
                project_id=proposal_ref["project_id"]
            ).first()

            if project is None:
                return Response(
                    {"detail": "پروژه موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            proposal = Proposal.objects.select_for_update().filter(
                proposal_id=proposal_id
            ).first()

            if proposal is None:
                return Response(
                    {"detail": "پیشنهاد موردنظر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if project.client.user_id != request.user.user_id:
                return Response(
                    {"detail": "شما مالک این پروژه نیستید."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if proposal.status != Proposal.Status.PENDING:
                return Response(
                    {
                        "detail": (
                            "فقط پیشنهادهای در انتظار بررسی "
                            "قابل رد هستند."
                        )
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            now = timezone.now()

            proposal.status = Proposal.Status.REJECTED

            proposal.save(
                update_fields=["status"]
            )

            # Offer معلق این پیشنهاد دیگر معتبر نیست.
            Offer.objects.filter(
                proposal=proposal,
                status=Offer.Status.PENDING,
            ).update(
                status=Offer.Status.EXPIRED,
                responded_at=now,
            )

        return Response(
            {
                "detail": "پیشنهاد با موفقیت رد شد.",
                "proposal_status": proposal.status,
                "project_status": project.status,
            },
            status=status.HTTP_200_OK,
        )



class UserProfileView(MarketplaceAPIView):
    permission_classes = [IsMarketplaceAuthenticated, IsNotAdmin]

    def get(self, request):
        user = request.user

        is_client = has_role(user, "Client")
        is_freelancer = has_role(user, "Freelancer")
        is_admin = has_role(user, "Admin")

        if not is_client and not is_freelancer:
            return Response(
                {
                    "detail": (
                        "حساب کاربری شما نقش معتبری "
                        "برای استفاده از بازار کار ندارد."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        client = ClientProfile.objects.filter(
            user_id=user.user_id
        ).first()

        freelancer = FreelancerProfile.objects.filter(
            user_id=user.user_id
        ).first()

        skill_ids = []
        skill_proficiencies = []

        if is_freelancer and freelancer is not None:
            freelancer_skills = (
                FreelancerSkill.objects
                .filter(freelancer=freelancer)
                .select_related("skill")
                .order_by("skill_id")
            )

            skill_ids = [
                item.skill_id
                for item in freelancer_skills
            ]

            skill_proficiencies = [
                {
                    "skill_id": item.skill_id,
                    "skill_name": item.skill.skill_name,
                    "proficiency_level": item.proficiency_level,
                }
                for item in freelancer_skills
            ]

        received_reviews = user.received_reviews.all()

        rating_summary = received_reviews.aggregate(
            average_rating=Avg("rating"),
            review_count=Count("review_id"),
        )

        active_role = get_active_role(request)

        return Response({
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": active_role,
            "active_role": active_role,
            "roles": [
                role
                for role, enabled in (
                    ("client", is_client),
                    ("freelancer", is_freelancer),
                    ("admin", is_admin),
                )
                if enabled
            ],

            # اطلاعات فریلنسر
            "headline": freelancer.headline if freelancer else None,
            "bio": freelancer.bio if freelancer else None,
            "location": freelancer.location if freelancer else None,
            "education": freelancer.education if freelancer else None,
            "certificates": (
                freelancer.certificates if freelancer else None
            ),
            "skills": skill_ids,
            "skill_proficiencies": skill_proficiencies,

            # اطلاعات کارفرما
            "company_name": client.company_name if client else None,
            "company_description": client.description if client else None,

            # امتیازها و نظرات
            "average_rating": rating_summary["average_rating"],
            "review_count": rating_summary["review_count"],
            "reviews": [
                {
                    "project_id": review.project_id,
                    "reviewer_username": review.reviewer.username,
                    "rating": review.rating,
                    "comment": review.comment,
                    "created_at": review.created_at,
                }
                for review in received_reviews.select_related(
                    "reviewer",
                    "project",
                )[:20]
            ],
        })

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            data=request.data,
            partial=True,
            context={
                "user": request.user,
                "active_role": get_active_role(request),
            },
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        user = request.user

        freelancer_fields = {
            "headline",
            "bio",
            "location",
            "education",
            "certificates",
            "skills",
            "skill_proficiencies",
        }

        client_fields = {
            "company_name",
            "company_description",
        }

        if freelancer_fields.intersection(data):
            if not FreelancerProfile.objects.filter(
                user_id=user.user_id
            ).exists():
                return Response(
                    {"detail": "پروفایل فریلنسر پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        if client_fields.intersection(data):
            if not ClientProfile.objects.filter(
                user_id=user.user_id
            ).exists():
                return Response(
                    {"detail": "پروفایل کارفرما پیدا نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        with transaction.atomic():

            # به‌روزرسانی اطلاعات عمومی کاربر
            user_fields = (
                "first_name",
                "last_name",
                "email",
            )

            changed_user_fields = [
                field
                for field in user_fields
                if field in data
            ]

            if changed_user_fields:
                for field in changed_user_fields:
                    setattr(user, field, data[field])

                user.last_updated_at = timezone.now()

                user.save(
                    update_fields=(
                        changed_user_fields + ["last_updated_at"]
                    )
                )

            # به‌روزرسانی پروفایل فریلنسر
            if freelancer_fields.intersection(data):
                freelancer = FreelancerProfile.objects.get(
                    user_id=user.user_id
                )

                profile_fields = (
                    "headline",
                    "bio",
                    "location",
                    "education",
                    "certificates",
                )

                changed_profile_fields = [
                    field
                    for field in profile_fields
                    if field in data
                ]

                for field in changed_profile_fields:
                    setattr(freelancer, field, data[field])

                if changed_profile_fields:
                    freelancer.save(
                        update_fields=changed_profile_fields
                    )

                # به‌روزرسانی مهارت‌ها
                if "skills" in data:
                    proficiency_map = {}

                    if "skill_proficiencies" in data:
                        proficiency_map = {
                            item["skill_id"]: item["proficiency_level"]
                            for item in data["skill_proficiencies"]
                        }

                    FreelancerSkill.objects.filter(
                        freelancer=freelancer
                    ).delete()

                    FreelancerSkill.objects.bulk_create([
                        FreelancerSkill(
                            freelancer=freelancer,
                            skill_id=skill_id,
                            proficiency_level=proficiency_map.get(
                                skill_id,
                                FreelancerSkill.Proficiency.INTERMEDIATE,
                            ),
                        )
                        for skill_id in data["skills"]
                    ])

            # به‌روزرسانی پروفایل کارفرما
            if client_fields.intersection(data):
                client = ClientProfile.objects.get(
                    user_id=user.user_id
                )

                update_fields = []

                if "company_name" in data:
                    client.company_name = data["company_name"]
                    update_fields.append("company_name")

                if "company_description" in data:
                    client.description = data["company_description"]
                    update_fields.append("description")

                if update_fields:
                    client.save(update_fields=update_fields)

        return self.get(request)
