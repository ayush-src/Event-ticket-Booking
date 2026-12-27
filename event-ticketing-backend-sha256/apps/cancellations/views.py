from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from django.conf import settings
from apps.cancellations.permissions import IsCustomer
from apps.cancellations.selectors import customer_refunds
from apps.cancellations.serializers import (
    CancellationCreateSerializer,
    CancellationPreviewSerializer,
    CancellationSerializer,
    RefundSerializer,
)
from apps.cancellations.services import (
    cancel_customer_booking,
    get_customer_refund,
    preview_customer_cancellation,
)


class BookingCancellationPreviewView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        preview = preview_customer_cancellation(
            customer_id=request.user.pk,
            booking_id=pk,
        )
        return Response(
            {
                **CancellationPreviewSerializer(preview).data,
                "currency": settings.TICKET_CURRENCY,
            }
        )


class BookingCancelView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, pk):
        serializer = CancellationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cancellation = cancel_customer_booking(
            customer=request.user,
            booking_id=pk,
            reason=serializer.validated_data["reason"],
            request=request,
        )
        return Response(
            CancellationSerializer(cancellation).data,
            status=status.HTTP_201_CREATED,
        )


class RefundListView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        refunds = customer_refunds(request.user.pk)
        return Response(RefundSerializer(refunds, many=True).data)


class RefundDetailView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        refund = get_customer_refund(
            customer_id=request.user.pk,
            refund_id=pk,
        )
        return Response(RefundSerializer(refund).data)
