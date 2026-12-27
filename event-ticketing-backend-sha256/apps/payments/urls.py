from django.urls import path

from apps.payments.views import PaymentDetailView, PaymentListCreateView

urlpatterns = [
    path("", PaymentListCreateView.as_view(), name="payment-list"),
    path("<int:pk>/", PaymentDetailView.as_view(), name="payment-detail"),
]
