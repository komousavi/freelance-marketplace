from django.urls import path

from hiring.views import (
    ProjectShortlistView,
    ProposalConversationView,
    CreateOfferView,
    MyOffersView,
    MySentOffersView,
    OfferDetailView,
    OfferDecisionView,
    OfferRevisionRequestView,
    OfferRevisionDecisionView,
    MyContractsView,
)


urlpatterns = [
    path(
        "projects/<int:project_id>/shortlist/",
        ProjectShortlistView.as_view(),
        name="project-shortlist",
    ),
    path(
        "proposals/<int:proposal_id>/conversation/",
        ProposalConversationView.as_view(),
        name="proposal-conversation",
    ),
    path(
        "proposals/<int:proposal_id>/offers/",
        CreateOfferView.as_view(),
        name="create-offer",
    ),
    path(
        "offers/mine/",
        MyOffersView.as_view(),
        name="my-offers",
    ),
    path(
        "offers/sent/",
        MySentOffersView.as_view(),
        name="my-sent-offers",
    ),
    path(
        "offers/<int:offer_id>/",
        OfferDetailView.as_view(),
        name="offer-detail",
    ),
    path(
        "offers/<int:offer_id>/decision/",
        OfferDecisionView.as_view(),
        name="offer-decision",
    ),
    path(
        "offers/<int:offer_id>/revision-requests/",
        OfferRevisionRequestView.as_view(),
        name="offer-revision-requests",
    ),
    path(
        "offers/<int:offer_id>/revision-requests/<int:request_id>/decision/",
        OfferRevisionDecisionView.as_view(),
        name="offer-revision-decision",
    ),
    path(
        "contracts/mine/",
        MyContractsView.as_view(),
        name="my-contracts",
    ),
]
