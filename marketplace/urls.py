
from django.urls import path

from marketplace.views import (
    CategoryListView,
    DecideProposalView,
    MyProjectsView,
    MyProposalsView,
    ProjectAutocompleteView,
    ProjectDetailView,
    ProjectListCreateView,
    PublishProjectView,
    SkillListView,
    SubmitProposalView,
    UserProfileView,
    WithdrawProposalView,
)

from marketplace.portfolio_views import (
    FreelancerPortfolioListView,
    PortfolioCreateView,
    PortfolioItemDetailView,
)

from marketplace.workspace_views import (
    ProjectWorkspaceDetailView,
    ProjectMessagesView,
    MarkProjectMessagesReadView,
    ProjectSubmissionsView,
    SubmissionDecisionView,
    ProjectReviewsView,
)


urlpatterns = [

    # =================================================
    # EXISTING ENDPOINTS
    # =================================================

    path(
        "categories/",
        CategoryListView.as_view(),
        name="category-list",
    ),

    path(
        "skills/",
        SkillListView.as_view(),
        name="skill-list",
    ),

    path(
        "projects/",
        ProjectListCreateView.as_view(),
        name="project-list-create",
    ),

    path(
        "projects/autocomplete/",
        ProjectAutocompleteView.as_view(),
        name="project-autocomplete",
    ),

    path(
        "projects/mine/",
        MyProjectsView.as_view(),
        name="my-projects",
    ),

    path(
        "projects/<int:project_id>/",
        ProjectDetailView.as_view(),
        name="project-detail",
    ),

    path(
        "projects/<int:project_id>/publish/",
        PublishProjectView.as_view(),
        name="project-publish",
    ),

    path(
        "projects/<int:project_id>/proposals/",
        SubmitProposalView.as_view(),
        name="submit-proposal",
    ),

    path(
        "proposals/mine/",
        MyProposalsView.as_view(),
        name="my-proposals",
    ),

    path(
        "proposals/<int:proposal_id>/withdraw/",
        WithdrawProposalView.as_view(),
        name="withdraw-proposal",
    ),

    path(
        "proposals/<int:proposal_id>/decision/",
        DecideProposalView.as_view(),
        name="decide-proposal",
    ),

    path(
        "profile/",
        UserProfileView.as_view(),
        name="user-profile",
    ),


    # =================================================
    # PROJECT WORKSPACE
    # =================================================

    path(
        "projects/<int:project_id>/workspace/",
        ProjectWorkspaceDetailView.as_view(),
        name="project-workspace-detail",
    ),

    # =================================================
    # 1. MESSAGES
    # =================================================

    path(
        "projects/<int:project_id>/messages/",
        ProjectMessagesView.as_view(),
        name="project-messages",
    ),

    path(
        "projects/<int:project_id>/messages/read/",
        MarkProjectMessagesReadView.as_view(),
        name="mark-project-messages-read",
    ),


    # =================================================
    # 2. SUBMISSIONS
    # =================================================

    path(
        "projects/<int:project_id>/submissions/",
        ProjectSubmissionsView.as_view(),
        name="project-submissions",
    ),

    path(
        "submissions/<int:submission_id>/decision/",
        SubmissionDecisionView.as_view(),
        name="submission-decision",
    ),


    # =================================================
    # 3. REVIEWS
    # =================================================

    path(
        "projects/<int:project_id>/reviews/",
        ProjectReviewsView.as_view(),
        name="project-reviews",
    ),

    path(
        "portfolio/",
        PortfolioCreateView.as_view(),
        name="portfolio-create",
    ),

    path(
        "portfolio/<int:freelancer_id>/",
        FreelancerPortfolioListView.as_view(),
        name="freelancer-portfolio-list",
    ),

    path(
        "portfolio/items/<int:portfolio_id>/",
        PortfolioItemDetailView.as_view(),
        name="portfolio-item-detail",
    ),

]