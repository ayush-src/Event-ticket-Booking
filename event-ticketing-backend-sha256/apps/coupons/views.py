from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.pricing import build_price_quote
from apps.bookings.permissions import IsCustomer
from apps.coupons.models import Coupon
from apps.coupons.permissions import IsOrganiserOrAdministrator
from apps.coupons.serializers import CouponSerializer, CouponValidationSerializer
from apps.coupons.services import create_coupon, organiser_coupons, update_coupon
from apps.events.models import Event


class CouponValidateView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        serializer = CouponValidationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quote = build_price_quote(
            customer_id=request.user.pk,
            reservation_id=serializer.validated_data["reservation_id"],
            coupon_code=serializer.validated_data["coupon_code"],
        )
        return Response(
            {
                "valid": True,
                "coupon_code": quote["coupon"].code,
                "discount_amount": quote["discount_amount"],
                "subtotal": quote["subtotal"],
                "final_amount": quote["final_amount"],
                "expires_at": quote["expires_at"],
            }
        )


class OrganiserCouponListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get(self, request):
        coupons = organiser_coupons(request.user)
        event_id = request.query_params.get("event_id")
        if event_id:
            if not event_id.isdecimal():
                raise ValidationError({"event_id": "Use a positive integer."})
            coupons = coupons.filter(event_id=int(event_id))
        return Response(CouponSerializer(coupons, many=True).data)

    def post(self, request):
        serializer = CouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        coupon = create_coupon(
            user=request.user,
            data=serializer.validated_data,
            request=request,
        )
        return Response(
            CouponSerializer(coupon).data,
            status=status.HTTP_201_CREATED,
        )


class OrganiserCouponDetailView(APIView):
    permission_classes = [IsAuthenticated, IsOrganiserOrAdministrator]

    def get_object(self, request, pk, *, lock=False):
        coupons = Coupon.objects.all()
        if request.user.role.name.upper() not in {"ADMIN", "ADMINISTRATOR"}:
            coupons = coupons.filter(
                event_id__in=Event.objects.filter(
                    organiser_id=request.user.pk
                ).values_list("id", flat=True)
            )
        if lock:
            coupons = coupons.select_for_update()
        return get_object_or_404(coupons, pk=pk)

    def get(self, request, pk):
        coupon = self.get_object(request, pk)
        return Response(CouponSerializer(coupon).data)

    def patch(self, request, pk):
        coupon = self.get_object(request, pk)
        serializer = CouponSerializer(coupon, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        if not serializer.validated_data:
            raise ValidationError({"detail": "Provide at least one field to update."})
        updated = update_coupon(
            user=request.user,
            coupon_id=pk,
            data=serializer.validated_data,
            request=request,
        )
        return Response(CouponSerializer(updated).data)
