from django.urls import path

from apps.cancellations.views import RefundDetailView, RefundListView

urlpatterns = [
    path("refunds/", RefundListView.as_view(), name="refund-list"),
    path("refunds/<int:pk>/", RefundDetailView.as_view(), name="refund-detail"),
]
