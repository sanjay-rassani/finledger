"""`/api/v1/` URL aggregation (Req §8.3 URL path versioning).

Viewsets and auth/admin routes are registered here as each bounded context comes
online during Phase 1.
"""

from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts.api.views import AccountViewSet
from apps.audit.api.views import AuditViewSet
from apps.budgets.api.views import BudgetViewSet
from apps.exchange_rates.api.views import ExchangeRateViewSet
from apps.goals.api.views import GoalViewSet
from apps.notifications.api.views import NotificationViewSet
from apps.payments.api.views import PaymentViewSet, TransferViewSet
from apps.transactions.api.views import CategoryViewSet, TransactionViewSet
from apps.users.api import views as auth_views

router = DefaultRouter()
router.register("accounts", AccountViewSet, basename="account")
router.register("transactions", TransactionViewSet, basename="transaction")
router.register("categories", CategoryViewSet, basename="category")
router.register("payments", PaymentViewSet, basename="payment")
router.register("transfers", TransferViewSet, basename="transfer")
router.register("audit", AuditViewSet, basename="audit")
router.register("exchange-rates", ExchangeRateViewSet, basename="exchange-rate")
router.register("notifications", NotificationViewSet, basename="notification")
router.register("budgets", BudgetViewSet, basename="budget")
router.register("goals", GoalViewSet, basename="goal")

auth_patterns = [
    path("csrf", auth_views.CSRFView.as_view(), name="csrf"),
    path("register", auth_views.RegisterView.as_view(), name="register"),
    path("login", auth_views.LoginView.as_view(), name="login"),
    path("logout", auth_views.LogoutView.as_view(), name="logout"),
    path("token", auth_views.TokenObtainView.as_view(), name="token-obtain"),
    path("token/refresh", auth_views.TokenRefreshView.as_view(), name="token-refresh"),
    path("me", auth_views.MeView.as_view(), name="me"),
    path("sessions", auth_views.SessionListView.as_view(), name="sessions"),
    path("mfa/enable", auth_views.MFAEnableView.as_view(), name="mfa-enable"),
    path("mfa/confirm", auth_views.MFAConfirmView.as_view(), name="mfa-confirm"),
    path("mfa/disable", auth_views.MFADisableView.as_view(), name="mfa-disable"),
    path(
        "password/reset",
        auth_views.PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
    path(
        "password/reset/confirm",
        auth_views.PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
]

urlpatterns = [
    path("", include(router.urls)),
    path("auth/", include(auth_patterns)),
]
