from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reservations.permissions import IsCustomer
from apps.reservations.selectors import active_customer_reservations
from apps.reservations.serializers import (
    ReservationCreateSerializer,
    ReservationSerializer,
)
from apps.reservations.services import (
    create_reservation,
    get_customer_reservation,
    release_customer_reservation,
)


class ReservationListCreateView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        reservations = active_customer_reservations(request.user.pk, timezone.now())
        return Response(ReservationSerializer(reservations, many=True).data)

    def post(self, request):
        serializer = ReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reservation = create_reservation(
            customer=request.user,
            event_seat_ids=serializer.validated_data["event_seat_ids"],
        )
        return Response(
            ReservationSerializer(reservation).data,
            status=status.HTTP_201_CREATED,
        )


class ReservationDetailView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request, pk):
        reservation = get_customer_reservation(
            customer_id=request.user.pk,
            reservation_id=pk,
        )
        return Response(ReservationSerializer(reservation).data)

    def delete(self, request, pk):
        release_customer_reservation(
            customer_id=request.user.pk,
            reservation_id=pk,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
