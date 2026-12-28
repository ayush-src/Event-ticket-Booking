from django.urls import path

from apps.coupons.views import CouponValidateView

urlpatterns = [
    path("validate/", CouponValidateView.as_view(), name="coupon-validate"),
]
