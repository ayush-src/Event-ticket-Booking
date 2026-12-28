from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.payments.permissions import IsCustomer
from apps.payments.selectors import customer_payments
from apps.payments.serializers import PaymentCreateSerializer, PaymentSerializer
from apps.payments.services import create_simulated_payment, get_customer_payment


class PaymentListCreateView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        payments = customer_payments(request.user.pk)
        return Response(PaymentSerializer(payments, many=True).data)

    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment, created = create_simulated_payment(
            customer=request.user,
            booking_id=serializer.validated_data["booking_id"],
            payment_method=serializer.validated_data["payment_method"],
            idempotency_key=request.headers.get("Idempotency-Key", ""),
            request=request,
        )
        return Response(
            PaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PaymentDetailView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        payment = get_customer_payment(
            customer_id=request.user.pk,
            payment_id=pk,
        )
        return Response(PaymentSerializer(payment).data)
