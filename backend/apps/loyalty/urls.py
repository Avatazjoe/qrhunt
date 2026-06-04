"""apps/loyalty/urls.py"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import WalletView, StampCardViewSet, CouponViewSet, CashbackViewSet, MembershipViewSet

app_name = "loyalty"
router = DefaultRouter()
router.register("stamps", StampCardViewSet, basename="stamp")
router.register("coupons", CouponViewSet, basename="coupon")
router.register("cashback", CashbackViewSet, basename="cashback")
router.register("memberships", MembershipViewSet, basename="membership")

urlpatterns = [
    path("wallet/", WalletView.as_view(), name="wallet"),
    path("", include(router.urls)),
]
