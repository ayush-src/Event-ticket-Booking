from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.venues.models import Section, Seat, Venue
from apps.venues.permissions import IsVenueManager
from apps.venues.selectors import venue_queryset
from apps.venues.serializers import (
    BulkSeatCreationSerializer,
    SectionSerializer,
    SeatSerializer,
    VenueSeatLayoutSerializer,
    VenueSerializer,
)
from apps.venues.services import (
    create_seats_in_bulk,
    create_section,
    update_venue_seat,
)


class VenueListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsVenueManager]
    serializer_class = VenueSerializer

    def get_queryset(self):
        return Venue.objects.order_by("id")

    def perform_create(self, serializer):
        serializer.save(created_at=timezone.now())


class VenueDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsVenueManager]
    serializer_class = VenueSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return Venue.objects.all()


class VenueSectionListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsVenueManager]
    serializer_class = SectionSerializer

    def get_queryset(self):
        venue = get_object_or_404(Venue, pk=self.kwargs["venue_id"])
        return Section.objects.filter(venue=venue).order_by("name", "id")

    def perform_create(self, serializer):
        section = create_section(
            venue_id=self.kwargs["venue_id"],
            validated_data=serializer.validated_data,
        )
        serializer.instance = section


class SectionSeatBulkCreateView(APIView):
    permission_classes = [IsVenueManager]

    def post(self, request, section_id):
        serializer = BulkSeatCreationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        seats = create_seats_in_bulk(
            section_id=section_id,
            rows=serializer.validated_data["rows"],
        )
        return Response(
            SeatSerializer(seats, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class VenueSeatLayoutView(generics.RetrieveAPIView):
    permission_classes = [IsVenueManager]
    serializer_class = VenueSeatLayoutSerializer
    queryset = venue_queryset()


class VenueSeatDetailView(generics.UpdateAPIView):
    permission_classes = [IsVenueManager]
    serializer_class = SeatSerializer
    http_method_names = ["patch", "head", "options"]

    def get_queryset(self):
        return Seat.objects.select_related("section")

    def perform_update(self, serializer):
        update_venue_seat(serializer)
