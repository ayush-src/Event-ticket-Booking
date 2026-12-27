from django.urls import path

from apps.coupons.views import (
    OrganiserCouponDetailView,
    OrganiserCouponListCreateView,
)

urlpatterns = [
    path(
        "organiser/coupons/",
        OrganiserCouponListCreateView.as_view(),
        name="organiser-coupon-list",
    ),
    path(
        "organiser/coupons/<int:pk>/",
        OrganiserCouponDetailView.as_view(),
        name="organiser-coupon-detail",
    ),
]
