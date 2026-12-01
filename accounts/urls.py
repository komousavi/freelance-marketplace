from django.urls import path

from accounts.views import RegisterView
from accounts.session_views import (
    CsrfTokenView,
    SessionLoginView,
    SessionLogoutView,
    ForgotPasswordView,
    ResetPasswordView,
)

urlpatterns = [
    path("csrf/", CsrfTokenView.as_view(), name="csrf-token"),
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", SessionLoginView.as_view(), name="login"),
    path("logout/", SessionLogoutView.as_view(), name="logout"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset-password"),
]
