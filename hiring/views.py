from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import MarketplaceSessionAuthentication
from accounts.permissions import (
    IsMarketplaceAuthenticated,
    IsNotAdmin,
    has_role,
    get_active_role,
)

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

from hiring.serializers import (
    ShortlistCreateSerializer,
    ShortlistReadSerializer,
    ProposalMessageCreateSerializer,
    ProposalMessageReadSerializer,
    OfferCreateSerializer,
    OfferReadSerializer,
    OfferDecisionSerializer,
    ContractReadSerializer,
    ContractVersionReadSerializer,
    ContractChangeRequestCreateSerializer,
    ContractChangeRequestDecisionSerializer,
    ContractChangeRequestReadSerializer,
)


class HiringAPIView(APIView):
    authentication_classes = [MarketplaceSessionAuthentication]
    permission_classes = [
        IsMarketplaceAuthenticated,
        IsNotAdmin,
    ]


def is_project_client(request, project):
    return (
        project.client.user_id == request.user.user_id
        and has_role(request.user, "Client")
        and get_active_role(request) == "client"
    )


def is_proposal_freelancer(request, proposal):
    return (
        proposal.freelancer.user_id == request.user.user_id
        and has_role(request.user, "Freelancer")
        and get_active_role(request) == "freelancer"
    )


def is_offer_client(request, offer):
    return (
        offer.client_id == request.user.user_id
        and has_role(request.user, "Client")
        and get_active_role(request) == "client"
    )


def is_offer_freelancer(request, offer):
    return (
        offer.freelancer_id == request.user.user_id
        and has_role(request.user, "Freelancer")
        and get_active_role(request) == "freelancer"
    )


def hiring_access_denied():
    return Response(
        {"detail": "شما اجازه انجام این عملیات را ندارید."},
        status=status.HTTP_403_FORBIDDEN,
    )


def offer_relationships_are_valid(offer):
    return (
        offer.project_id == offer.proposal.project_id
        and offer.freelancer_id == offer.proposal.freelancer.user_id
        and offer.client_id == offer.project.client.user_id
    )


def get_current_offer_version(offer, lock=False):
    versions = ContractVersion.objects.filter(offer=offer)
    if lock:
        versions = versions.select_for_update()

    current = versions.filter(is_current=True).first()
    if current is not None:
        return current

    # سازگاری با Offerهایی که پیش از اضافه‌شدن نسخه‌بندی ایجاد شده‌اند.
    latest = versions.order_by("-version_number").first()
    if latest is not None:
        latest.is_current = True
        latest.save(update_fields=["is_current"])
        return latest

    return ContractVersion.objects.create(
        offer=offer,
        version_number=1,
        pricing_type=offer.pricing_type,
        amount=offer.amount,
        estimated_days=offer.estimated_days,
        contract_terms=offer.contract_terms,
        created_by=offer.client,
        is_current=True,
    )


def cancel_pending_change_requests(offer_queryset, now):
    ContractChangeRequest.objects.filter(
        offer__in=offer_queryset,
        status=ContractChangeRequest.Status.PENDING,
    ).update(
        status=ContractChangeRequest.Status.CANCELLED,
        responded_at=now,
        response_note="فرآیند Offer به پایان رسیده است.",
    )


# =====================================================
# SHORTLIST
# =====================================================

class ProjectShortlistView(HiringAPIView):
    def get_project(self, project_id):
        return Project.objects.select_related(
            "client__user"
        ).filter(project_id=project_id).first()

    def get(self, request, project_id):
        project = self.get_project(project_id)
        if project is None:
            return Response(
                {"detail": "پروژه موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not is_project_client(request, project):
            return hiring_access_denied()

        entries = ShortlistEntry.objects.filter(
            project=project
        ).select_related("freelancer__user")

        return Response(ShortlistReadSerializer(entries, many=True).data)

    def post(self, request, project_id):
        project = self.get_project(project_id)
        if project is None:
            return Response(
                {"detail": "پروژه موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not is_project_client(request, project):
            return hiring_access_denied()

        if project.status != Project.Status.OPEN:
            return Response(
                {"detail": "فقط پروژه‌های باز دارای فهرست منتخب هستند."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = ShortlistCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        freelancer_id = serializer.validated_data["freelancer_id"]

        proposal_exists = Proposal.objects.filter(
            project=project,
            freelancer_id=freelancer_id,
            status=Proposal.Status.PENDING,
        ).exists()

        if not proposal_exists:
            return Response(
                {
                    "detail": (
                        "فقط فریلنسرهایی که برای این پروژه پیشنهاد "
                        "ارسال کرده‌اند قابل انتخاب هستند."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                entry, created = ShortlistEntry.objects.get_or_create(
                    project=project,
                    freelancer_id=freelancer_id,
                    defaults={"added_by": request.user},
                )
        except IntegrityError:
            entry = ShortlistEntry.objects.get(
                project=project,
                freelancer_id=freelancer_id,
            )
            created = False

        return Response(
            ShortlistReadSerializer(entry).data,
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            ),
        )

    def delete(self, request, project_id):
        project = self.get_project(project_id)
        if project is None:
            return Response(
                {"detail": "پروژه موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not is_project_client(request, project):
            return hiring_access_denied()

        freelancer_id = request.query_params.get("freelancer_id")
        if not freelancer_id or not freelancer_id.isdigit():
            return Response(
                {"freelancer_id": "شناسه فریلنسر معتبر نیست."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        deleted, _ = ShortlistEntry.objects.filter(
            project=project,
            freelancer_id=int(freelancer_id),
        ).delete()

        if not deleted:
            return Response(
                {"detail": "این فریلنسر در فهرست منتخب وجود ندارد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {"detail": "فریلنسر از فهرست منتخب حذف شد."},
            status=status.HTTP_200_OK,
        )


# =====================================================
# PRE-CONTRACT MESSAGING
# =====================================================

class ProposalConversationView(HiringAPIView):
    def get_proposal(self, proposal_id):
        return Proposal.objects.select_related(
            "project__client__user",
            "freelancer__user",
        ).filter(proposal_id=proposal_id).first()

    def get(self, request, proposal_id):
        proposal = self.get_proposal(proposal_id)
        if proposal is None:
            return Response(
                {"detail": "پیشنهاد موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        is_client = is_project_client(request, proposal.project)
        is_freelancer = is_proposal_freelancer(request, proposal)
        if not (is_client or is_freelancer):
            return hiring_access_denied()

        conversation, _ = ProposalConversation.objects.get_or_create(
            proposal=proposal
        )

        ProposalMessage.objects.filter(
            conversation=conversation,
            read_at__isnull=True,
        ).exclude(sender=request.user).update(read_at=timezone.now())

        messages = conversation.messages.select_related("sender").all()
        return Response({
            "conversation_id": conversation.conversation_id,
            "proposal_id": proposal.proposal_id,
            "project_id": proposal.project_id,
            "messages": ProposalMessageReadSerializer(
                messages,
                many=True,
            ).data,
        })

    def post(self, request, proposal_id):
        proposal = self.get_proposal(proposal_id)
        if proposal is None:
            return Response(
                {"detail": "پیشنهاد موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        is_client = is_project_client(request, proposal.project)
        is_freelancer = is_proposal_freelancer(request, proposal)
        if not (is_client or is_freelancer):
            return hiring_access_denied()

        if proposal.status != Proposal.Status.PENDING:
            return Response(
                {
                    "detail": (
                        "ارسال پیام برای پیشنهاد ردشده یا انصراف‌داده‌شده "
                        "امکان‌پذیر نیست."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        serializer = ProposalMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            conversation, _ = ProposalConversation.objects.get_or_create(
                proposal=proposal
            )
            message = ProposalMessage.objects.create(
                conversation=conversation,
                sender=request.user,
                message_text=serializer.validated_data["message_text"],
            )
            conversation.save(update_fields=["updated_at"])

        message = ProposalMessage.objects.select_related("sender").get(
            message_id=message.message_id
        )
        return Response(
            ProposalMessageReadSerializer(message).data,
            status=status.HTTP_201_CREATED,
        )


# =====================================================
# CREATE OFFER
# =====================================================

class CreateOfferView(HiringAPIView):
    def post(self, request, proposal_id):
        serializer = OfferCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                proposal_ref = Proposal.objects.filter(
                    proposal_id=proposal_id
                ).values("project_id").first()

                if proposal_ref is None:
                    return Response(
                        {"detail": "پیشنهاد موردنظر پیدا نشد."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                project = Project.objects.select_for_update().select_related(
                    "client__user"
                ).get(project_id=proposal_ref["project_id"])

                proposal = Proposal.objects.select_for_update().select_related(
                    "freelancer__user"
                ).get(proposal_id=proposal_id)

                if not is_project_client(request, project):
                    return hiring_access_denied()

                if project.status != Project.Status.OPEN:
                    return Response(
                        {"detail": "پروژه در وضعیت قابل استخدام نیست."},
                        status=status.HTTP_409_CONFLICT,
                    )

                if proposal.status != Proposal.Status.PENDING:
                    return Response(
                        {
                            "detail": (
                                "فقط پیشنهادهای در انتظار بررسی "
                                "قابل انتخاب هستند."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                existing_offer = Offer.objects.filter(
                    proposal=proposal,
                    status=Offer.Status.PENDING,
                ).exists()

                if existing_offer:
                    return Response(
                        {
                            "detail": (
                                "برای این پیشنهاد یک Offer در انتظار پاسخ وجود دارد."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                pricing_type = (
                    Offer.PricingType.FIXED
                    if project.pricing_type == Project.PricingType.FIXED
                    else Offer.PricingType.HOURLY
                )

                offer = Offer.objects.create(
                    proposal=proposal,
                    project=project,
                    client=request.user,
                    freelancer=proposal.freelancer.user,
                    pricing_type=pricing_type,
                    amount=serializer.validated_data["amount"],
                    estimated_days=serializer.validated_data["estimated_days"],
                    contract_terms=serializer.validated_data["contract_terms"],
                )

                # نسخه اول قرارداد هم‌زمان با ایجاد Offer ثبت می‌شود.
                ContractVersion.objects.create(
                    offer=offer,
                    version_number=1,
                    pricing_type=offer.pricing_type,
                    amount=offer.amount,
                    estimated_days=offer.estimated_days,
                    contract_terms=offer.contract_terms,
                    created_by=request.user,
                    is_current=True,
                )

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "ثبت Offer انجام نشد؛ ممکن است پیشنهاد دیگری "
                        "هم‌زمان برای این درخواست ثبت شده باشد."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        offer = Offer.objects.select_related(
            "project",
            "client",
            "freelancer",
        ).prefetch_related(
            "contract_versions",
            "change_requests",
        ).get(offer_id=offer.offer_id)

        return Response(
            OfferReadSerializer(offer).data,
            status=status.HTTP_201_CREATED,
        )


# =====================================================
# FREELANCER OFFERS
# =====================================================

class MyOffersView(HiringAPIView):
    def get(self, request):
        if (
            not has_role(request.user, "Freelancer")
            or get_active_role(request) != "freelancer"
        ):
            return hiring_access_denied()

        offers = Offer.objects.filter(
            freelancer=request.user
        ).select_related(
            "project",
            "client",
            "proposal",
        ).prefetch_related(
            "contract_versions",
            "change_requests",
        )

        return Response(OfferReadSerializer(offers, many=True).data)


class MySentOffersView(HiringAPIView):
    def get(self, request):
        if (
            not has_role(request.user, "Client")
            or get_active_role(request) != "client"
        ):
            return hiring_access_denied()

        offers = Offer.objects.filter(
            client=request.user
        ).select_related(
            "project",
            "freelancer",
            "proposal",
        ).prefetch_related(
            "contract_versions",
            "change_requests",
        )
        return Response(OfferReadSerializer(offers, many=True).data)


class OfferDetailView(HiringAPIView):
    def get(self, request, offer_id):
        offer = Offer.objects.select_related(
            "project__client__user",
            "proposal__freelancer__user",
            "client",
            "freelancer",
        ).prefetch_related(
            "contract_versions",
            "change_requests",
        ).filter(offer_id=offer_id).first()

        if offer is None:
            return Response(
                {"detail": "پیشنهاد همکاری موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not (
            is_offer_client(request, offer)
            or is_offer_freelancer(request, offer)
        ):
            return hiring_access_denied()

        return Response(OfferReadSerializer(offer).data)


# =====================================================
# CONTRACT CHANGE REQUESTS
# =====================================================

class OfferRevisionRequestView(HiringAPIView):
    def get_offer(self, offer_id):
        return Offer.objects.select_related(
            "project__client__user",
            "proposal__freelancer__user",
            "client",
            "freelancer",
        ).filter(offer_id=offer_id).first()

    def get(self, request, offer_id):
        offer = self.get_offer(offer_id)
        if offer is None:
            return Response(
                {"detail": "پیشنهاد همکاری موردنظر پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not (
            is_offer_client(request, offer)
            or is_offer_freelancer(request, offer)
        ):
            return hiring_access_denied()

        requests = ContractChangeRequest.objects.filter(
            offer=offer
        ).select_related(
            "based_on_version",
            "requested_by",
            "responded_by",
        )
        return Response(
            ContractChangeRequestReadSerializer(
                requests,
                many=True,
            ).data
        )

    def post(self, request, offer_id):
        serializer = ContractChangeRequestCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                offer_ref = Offer.objects.filter(
                    offer_id=offer_id
                ).values("project_id").first()

                if offer_ref is None:
                    return Response(
                        {"detail": "پیشنهاد همکاری موردنظر پیدا نشد."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                Project.objects.select_for_update().get(
                    project_id=offer_ref["project_id"]
                )

                offer = Offer.objects.select_for_update().select_related(
                    "project__client__user",
                    "proposal__freelancer__user",
                    "client",
                    "freelancer",
                ).get(offer_id=offer_id)

                if not is_offer_freelancer(request, offer):
                    return hiring_access_denied()

                if not offer_relationships_are_valid(offer):
                    return Response(
                        {
                            "detail": (
                                "ارتباط Offer با پروژه، کلاینت و فریلنسر معتبر نیست."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                if offer.status != Offer.Status.PENDING:
                    return Response(
                        {
                            "detail": (
                                "برای Offer تعیین‌تکلیف‌شده امکان درخواست اصلاح وجود ندارد."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                if offer.project.status != Project.Status.OPEN:
                    return Response(
                        {"detail": "پروژه دیگر در وضعیت قابل استخدام نیست."},
                        status=status.HTTP_409_CONFLICT,
                    )

                if Contract.objects.filter(offer=offer).exists():
                    return Response(
                        {"detail": "برای این Offer قرارداد نهایی ایجاد شده است."},
                        status=status.HTTP_409_CONFLICT,
                    )

                if ContractChangeRequest.objects.filter(
                    offer=offer,
                    status=ContractChangeRequest.Status.PENDING,
                ).exists():
                    return Response(
                        {
                            "detail": (
                                "یک درخواست اصلاح قرارداد در انتظار بررسی است."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                current_version = get_current_offer_version(offer, lock=True)
                change_request = ContractChangeRequest.objects.create(
                    offer=offer,
                    based_on_version=current_version,
                    requested_by=request.user,
                    requested_changes=serializer.validated_data[
                        "requested_changes"
                    ],
                )

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "درخواست اصلاح دیگری هم‌زمان ثبت شده است؛ "
                        "لطفاً فهرست درخواست‌ها را دوباره بررسی کنید."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            ContractChangeRequestReadSerializer(change_request).data,
            status=status.HTTP_201_CREATED,
        )


class OfferRevisionDecisionView(HiringAPIView):
    def post(self, request, offer_id, request_id):
        serializer = ContractChangeRequestDecisionSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            with transaction.atomic():
                offer_ref = Offer.objects.filter(
                    offer_id=offer_id
                ).values("project_id").first()

                if offer_ref is None:
                    return Response(
                        {"detail": "پیشنهاد همکاری موردنظر پیدا نشد."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                Project.objects.select_for_update().get(
                    project_id=offer_ref["project_id"]
                )

                offer = Offer.objects.select_for_update().select_related(
                    "project__client__user",
                    "proposal__freelancer__user",
                    "client",
                    "freelancer",
                ).get(offer_id=offer_id)

                if not is_offer_client(request, offer):
                    return hiring_access_denied()

                if not offer_relationships_are_valid(offer):
                    return Response(
                        {
                            "detail": (
                                "ارتباط Offer با پروژه، کلاینت و فریلنسر معتبر نیست."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                change_request = ContractChangeRequest.objects.select_for_update(
                ).select_related(
                    "based_on_version"
                ).filter(
                    request_id=request_id,
                    offer=offer,
                ).first()

                if change_request is None:
                    return Response(
                        {"detail": "درخواست اصلاح قرارداد پیدا نشد."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                if change_request.status != ContractChangeRequest.Status.PENDING:
                    return Response(
                        {
                            "detail": (
                                "این درخواست اصلاح قبلاً تعیین‌تکلیف شده است."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                if offer.status != Offer.Status.PENDING:
                    return Response(
                        {"detail": "Offer دیگر در وضعیت انتظار پاسخ نیست."},
                        status=status.HTTP_409_CONFLICT,
                    )

                if offer.project.status != Project.Status.OPEN:
                    return Response(
                        {"detail": "پروژه دیگر در وضعیت قابل استخدام نیست."},
                        status=status.HTTP_409_CONFLICT,
                    )

                current_version = get_current_offer_version(offer, lock=True)
                if current_version.version_id != change_request.based_on_version_id:
                    return Response(
                        {
                            "detail": (
                                "نسخه قرارداد پس از ثبت این درخواست تغییر کرده است؛ "
                                "درخواست فعلی قابل اعمال نیست."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                now = timezone.now()
                change_request.responded_by = request.user
                change_request.responded_at = now
                change_request.response_note = data.get("response_note") or ""

                if data["action"] == "reject":
                    change_request.status = ContractChangeRequest.Status.REJECTED
                    change_request.save(
                        update_fields=[
                            "status",
                            "responded_by",
                            "responded_at",
                            "response_note",
                        ]
                    )
                    return Response(
                        {
                            "detail": (
                                "درخواست اصلاح رد شد. فریلنسر می‌تواند "
                                "نسخه فعلی را بپذیرد یا Offer را رد کند."
                            ),
                            "request": ContractChangeRequestReadSerializer(
                                change_request
                            ).data,
                        },
                        status=status.HTTP_200_OK,
                    )

                # پذیرش درخواست، نسخه جدید ایجاد می‌کند و نسخه قبلی حفظ می‌شود.
                current_version.is_current = False
                current_version.save(update_fields=["is_current"])

                new_version = ContractVersion.objects.create(
                    offer=offer,
                    version_number=current_version.version_number + 1,
                    pricing_type=current_version.pricing_type,
                    amount=data.get("amount", current_version.amount),
                    estimated_days=data.get(
                        "estimated_days",
                        current_version.estimated_days,
                    ),
                    contract_terms=data.get(
                        "revised_contract_terms",
                        current_version.contract_terms,
                    ),
                    created_by=request.user,
                    client_signed_at=now,
                    freelancer_signed_at=None,
                    is_current=True,
                    source_request=change_request,
                )

                change_request.status = ContractChangeRequest.Status.ACCEPTED
                change_request.save(
                    update_fields=[
                        "status",
                        "responded_by",
                        "responded_at",
                        "response_note",
                    ]
                )

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "ثبت نسخه جدید قرارداد با تداخل هم‌زمانی مواجه شد؛ "
                        "لطفاً دوباره تلاش کنید."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "detail": (
                    "درخواست اصلاح پذیرفته شد. نسخه جدید قرارداد برای "
                    "امضای نهایی در اختیار فریلنسر قرار گرفت."
                ),
                "request": ContractChangeRequestReadSerializer(
                    change_request
                ).data,
                "new_version": ContractVersionReadSerializer(
                    new_version
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
# ACCEPT / REJECT OFFER AND SIGN CONTRACT
# =====================================================

class OfferDecisionView(HiringAPIView):
    def post(self, request, offer_id):
        serializer = OfferDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data["action"]

        if (
            not has_role(request.user, "Freelancer")
            or get_active_role(request) != "freelancer"
        ):
            return hiring_access_denied()

        try:
            with transaction.atomic():
                offer_ref = Offer.objects.filter(
                    offer_id=offer_id
                ).values("project_id").first()

                if offer_ref is None:
                    return Response(
                        {"detail": "پیشنهاد همکاری موردنظر پیدا نشد."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                # قفل پروژه، پذیرش هم‌زمان چند Offer برای یک پروژه را کنترل می‌کند.
                project = Project.objects.select_for_update().select_related(
                    "client__user"
                ).get(project_id=offer_ref["project_id"])

                offer = Offer.objects.select_for_update().select_related(
                    "proposal__freelancer__user",
                    "client",
                    "freelancer",
                    "project__client__user",
                ).get(offer_id=offer_id)

                if request.user.user_id != offer.freelancer_id:
                    return hiring_access_denied()

                if not offer_relationships_are_valid(offer):
                    return Response(
                        {
                            "detail": (
                                "ارتباط Offer با پروژه، کلاینت و فریلنسر معتبر نیست."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                if offer.status != Offer.Status.PENDING:
                    return Response(
                        {"detail": "این Offer قبلاً تعیین‌تکلیف شده است."},
                        status=status.HTTP_409_CONFLICT,
                    )

                pending_requests = ContractChangeRequest.objects.filter(
                    offer=offer,
                    status=ContractChangeRequest.Status.PENDING,
                )

                now = timezone.now()

                if action == "reject":
                    offer.status = Offer.Status.REJECTED
                    offer.responded_at = now
                    offer.save(update_fields=["status", "responded_at"])
                    pending_requests.update(
                        status=ContractChangeRequest.Status.CANCELLED,
                        responded_at=now,
                        response_note="فریلنسر Offer را رد کرد.",
                    )
                    return Response(
                        {
                            "detail": "Offer با موفقیت رد شد.",
                            "offer_status": offer.status,
                        },
                        status=status.HTTP_200_OK,
                    )

                if pending_requests.exists():
                    return Response(
                        {
                            "detail": (
                                "تا زمان پاسخ کلاینت به درخواست اصلاح قرارداد، "
                                "امکان امضای Offer وجود ندارد."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                if project.status != Project.Status.OPEN:
                    return Response(
                        {
                            "detail": (
                                "وضعیت پروژه اجازه پذیرش Offer را نمی‌دهد."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                proposal = Proposal.objects.select_for_update().select_related(
                    "freelancer__user"
                ).get(proposal_id=offer.proposal_id)

                if proposal.status != Proposal.Status.PENDING:
                    return Response(
                        {"detail": "پیشنهاد اولیه دیگر معتبر نیست."},
                        status=status.HTTP_409_CONFLICT,
                    )

                if Contract.objects.filter(project=project).exists():
                    return Response(
                        {"detail": "این پروژه قبلاً دارای قرارداد است."},
                        status=status.HTTP_409_CONFLICT,
                    )

                current_version = get_current_offer_version(offer, lock=True)
                start_date = timezone.localdate()
                end_date = start_date + timedelta(
                    days=current_version.estimated_days
                )

                # نسخه‌ای که فریلنسر می‌پذیرد، دقیقاً نسخه جاری است.
                current_version.freelancer_signed_at = now
                current_version.save(update_fields=["freelancer_signed_at"])

                contract = Contract.objects.create(
                    offer=offer,
                    project=project,
                    proposal=proposal,
                    version=current_version,
                    pricing_type=current_version.pricing_type,
                    price=current_version.amount,
                    start_date=start_date,
                    end_date=end_date,
                    status=Contract.Status.ACTIVE,
                    contract_terms=current_version.contract_terms,
                    description=(
                        f"قرارداد ایجادشده از Offer شماره {offer.offer_id} "
                        f"و نسخه {current_version.version_number}"
                    ),
                    client_signed_at=current_version.client_signed_at,
                    freelancer_signed_at=now,
                )

                offer.status = Offer.Status.ACCEPTED
                offer.responded_at = now
                offer.save(update_fields=["status", "responded_at"])

                proposal.status = Proposal.Status.ACCEPTED
                proposal.save(update_fields=["status"])

                other_pending_proposals = Proposal.objects.filter(
                    project=project,
                    status=Proposal.Status.PENDING,
                ).exclude(proposal_id=proposal.proposal_id)
                other_pending_proposals.update(
                    status=Proposal.Status.REJECTED
                )

                other_pending_offers = Offer.objects.filter(
                    project=project,
                    status=Offer.Status.PENDING,
                ).exclude(offer_id=offer.offer_id)
                cancel_pending_change_requests(other_pending_offers, now)
                other_pending_offers.update(
                    status=Offer.Status.EXPIRED,
                    responded_at=now,
                )

                project.status = Project.Status.IN_PROGRESS
                project.updated_at = now
                project.save(update_fields=["status", "updated_at"])

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "ایجاد قرارداد امکان‌پذیر نیست؛ "
                        "احتمالاً قرارداد دیگری برای پروژه ثبت شده است."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        contract = Contract.objects.select_related(
            "project__client__user",
            "proposal__freelancer__user",
            "offer",
            "version",
        ).get(contract_id=contract.contract_id)

        return Response(
            {
                "detail": (
                    "Offer پذیرفته شد، نسخه قرارداد امضا و قرارداد فعال شد."
                ),
                "offer_status": offer.status,
                "project_status": project.status,
                "contract": ContractReadSerializer(contract).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =====================================================
# CONTRACTS
# =====================================================

class MyContractsView(HiringAPIView):
    def get(self, request):
        active_role = get_active_role(request)
        user_id = request.user.user_id

        if (
            active_role == "client"
            and has_role(request.user, "Client")
        ):
            contracts = Contract.objects.filter(
                project__client__user_id=user_id
            )
        elif (
            active_role == "freelancer"
            and has_role(request.user, "Freelancer")
        ):
            contracts = Contract.objects.filter(
                proposal__freelancer__user_id=user_id
            )
        else:
            return hiring_access_denied()

        contracts = contracts.select_related(
            "project__client__user",
            "proposal__freelancer__user",
            "version",
        ).order_by("-start_date")

        return Response(
            ContractReadSerializer(contracts, many=True).data
        )
