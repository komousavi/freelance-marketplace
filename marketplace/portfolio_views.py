from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import MarketplaceSessionAuthentication
from accounts.permissions import (
    IsMarketplaceAuthenticated,
    IsNotAdmin,
)
from accounts.models import FreelancerProfile

from accounts import permissions as account_permissions

from marketplace.models import PortfolioItem
from marketplace.portfolio_serializers import PortfolioItemSerializer


class PortfolioBaseView(APIView):

    authentication_classes = [
        MarketplaceSessionAuthentication,
    ]

    permission_classes = [
        IsMarketplaceAuthenticated,
        IsNotAdmin,
    ]

    def get_active_marketplace_role(self, request):
        """
        بررسی نقش فعال کاربر و اطمینان از داشتن نقش متناظر.
        """

        active_role = account_permissions.get_active_role(request)

        if active_role == "freelancer":
            if account_permissions.has_role(
                request.user,
                "Freelancer",
            ):
                return "freelancer"

        elif active_role == "client":
            if account_permissions.has_role(
                request.user,
                "Client",
            ):
                return "client"

        return None

    def get_freelancer_profile(self, user):
        return FreelancerProfile.objects.filter(
            user_id=user.user_id,
        ).first()

    def check_portfolio_access(self, request):
        """
        فقط کارفرما و فریلنسر با نقش فعال معتبر اجازه مشاهده دارند.
        """

        active_role = self.get_active_marketplace_role(request)

        if active_role is None:
            return None

        return active_role

    def is_owner(self, request, portfolio_item):
        return (
            portfolio_item.freelancer.user_id
            == request.user.user_id
        )


class FreelancerPortfolioListView(PortfolioBaseView):
    """
    مشاهده نمونه‌کارهای یک فریلنسر.
    """

    def get(self, request, freelancer_id):

        active_role = self.check_portfolio_access(request)

        if active_role is None:
            return Response(
                {
                    "detail": "برای مشاهده نمونه‌کارها باید نقش معتبر بازار کار داشته باشید."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        portfolio_items = PortfolioItem.objects.filter(
            freelancer_id=freelancer_id,
        ).select_related(
            "freelancer",
        ).order_by(
            "-created_at",
            "-portfolio_id",
        )

        serializer = PortfolioItemSerializer(
            portfolio_items,
            many=True,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


class PortfolioCreateView(PortfolioBaseView):
    """
    ثبت نمونه‌کار توسط فریلنسر.
    """

    def post(self, request):

        active_role = self.check_portfolio_access(request)

        if active_role != "freelancer":
            return Response(
                {
                    "detail": "فقط فریلنسر با نقش فعال فریلنسر می‌تواند نمونه‌کار ثبت کند."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        freelancer_profile = self.get_freelancer_profile(
            request.user,
        )

        if freelancer_profile is None:
            return Response(
                {
                    "detail": "پروفایل فریلنسر برای این کاربر پیدا نشد."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = PortfolioItemSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        portfolio_item = serializer.save(
            freelancer=freelancer_profile,
        )

        return Response(
            PortfolioItemSerializer(portfolio_item).data,
            status=status.HTTP_201_CREATED,
        )


class PortfolioItemDetailView(PortfolioBaseView):
    """
    مشاهده، ویرایش و حذف یک نمونه‌کار.
    """

    def get_object(self, portfolio_id):
        return get_object_or_404(
            PortfolioItem.objects.select_related(
                "freelancer",
            ),
            portfolio_id=portfolio_id,
        )

    def get(self, request, portfolio_id):

        active_role = self.check_portfolio_access(request)

        if active_role is None:
            return Response(
                {
                    "detail": "برای مشاهده نمونه‌کار باید نقش معتبر بازار کار داشته باشید."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        portfolio_item = self.get_object(portfolio_id)

        serializer = PortfolioItemSerializer(
            portfolio_item,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def put(self, request, portfolio_id):
        return self.update_item(
            request,
            portfolio_id,
            partial=False,
        )

    def patch(self, request, portfolio_id):
        return self.update_item(
            request,
            portfolio_id,
            partial=True,
        )

    def update_item(self, request, portfolio_id, partial):

        active_role = self.check_portfolio_access(request)

        if active_role != "freelancer":
            return Response(
                {
                    "detail": "فقط فریلنسر با نقش فعال فریلنسر می‌تواند نمونه‌کار را ویرایش کند."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        portfolio_item = self.get_object(portfolio_id)

        if not self.is_owner(request, portfolio_item):
            return Response(
                {
                    "detail": "شما اجازه ویرایش این نمونه‌کار را ندارید."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = PortfolioItemSerializer(
            portfolio_item,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)

        portfolio_item = serializer.save()

        return Response(
            PortfolioItemSerializer(portfolio_item).data,
            status=status.HTTP_200_OK,
        )

    def delete(self, request, portfolio_id):

        active_role = self.check_portfolio_access(request)

        if active_role != "freelancer":
            return Response(
                {
                    "detail": "فقط فریلنسر با نقش فعال فریلنسر می‌تواند نمونه‌کار را حذف کند."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        portfolio_item = self.get_object(portfolio_id)

        if not self.is_owner(request, portfolio_item):
            return Response(
                {
                    "detail": "شما اجازه حذف این نمونه‌کار را ندارید."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        portfolio_item.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )