from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.events.models import Event, EventCategory, TicketCategory
from apps.events.permissions import IsCustomer, IsOrganiser
from apps.events.selectors import (
    get_discoverable_events,
    get_event_categories,
    get_event_detail_queryset,
    get_event_seat_map,
    get_event_staff,
    get_organiser_events,
    get_recommended_events,
    get_seat_suggestions,
    get_ticket_availability,
)
from apps.events.serializers import (
    EventCategorySerializer,
    EventDetailSerializer,
    EventListSerializer,
    EventSeatMapSerializer,
    EventSeatStatusSerializer,
    EventStaffAssignmentSerializer,
    EventStaffSerializer,
    OrganiserEventSerializer,
    OrganiserStaffLookupSerializer,
    OrganiserTicketCategorySerializer,
    PostponeEventSerializer,
    SeatSuggestionQuerySerializer,
)
from apps.users.models import User
from apps.users.permissions import IsAdministrator
from apps.events.services import (
    assign_event_staff,
    cancel_event,
    generate_event_seats,
    get_owned_event,
    parse_event_filters,
    parse_seat_suggestion_filters,
    postpone_event,
    publish_event,
    remove_event_staff,
    update_event_seat,
    update_ticket_category,
)


class EventCategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = EventCategorySerializer

    def get_queryset(self):
        return get_event_categories()


class AdminEventCategoryListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdministrator]
    serializer_class = EventCategorySerializer

    def get_queryset(self):
        return EventCategory.objects.order_by("name", "id")

    def perform_create(self, serializer):
        serializer.save(created_at=timezone.now())


class OrganiserEventCategoryListView(generics.ListAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = EventCategorySerializer

    def get_queryset(self):
        return EventCategory.objects.order_by("name", "id")


class EventListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = EventListSerializer

    def get_queryset(self):
        filters = parse_event_filters(self.request.query_params)
        return get_discoverable_events(**filters)


class EventDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = EventDetailSerializer
    queryset = get_event_detail_queryset()


class RecommendedEventListView(generics.ListAPIView):
    permission_classes = [IsCustomer]
    serializer_class = EventListSerializer

    def get_queryset(self):
        return get_recommended_events(self.request.user)


class EventSeatMapView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = EventSeatMapSerializer

    def get_queryset(self):
        event = get_object_or_404(
            Event,
            pk=self.kwargs["event_id"],
            status="PUBLISHED",
        )
        return get_event_seat_map(event.pk)


class EventAvailabilityView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, event_id):
        event = get_object_or_404(Event, pk=event_id, status="PUBLISHED")
        return Response(
            {
                "event_id": event.pk,
                "ticket_categories": get_ticket_availability(event.pk),
            }
        )


class EventSeatSuggestionsView(generics.ListAPIView):
    permission_classes = [IsCustomer]
    serializer_class = EventSeatMapSerializer

    def get_queryset(self):
        get_object_or_404(
            Event,
            pk=self.kwargs["event_id"],
            status="PUBLISHED",
        )
        filters = parse_seat_suggestion_filters(self.request.query_params)
        serializer = SeatSuggestionQuerySerializer(data=filters)
        serializer.is_valid(raise_exception=True)
        return get_seat_suggestions(self.kwargs["event_id"], serializer.validated_data)


class OrganiserEventListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = OrganiserEventSerializer

    def get_queryset(self):
        return get_organiser_events(self.request.user)

    def perform_create(self, serializer):
        now = timezone.now()
        serializer.save(
            organiser_id=self.request.user.pk,
            status="DRAFT",
            published_at=None,
            created_at=now,
            updated_at=now,
        )


class OrganiserEventDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = OrganiserEventSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return get_organiser_events(self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_at=timezone.now())


class OrganiserEventActionView(APIView):
    permission_classes = [IsOrganiser]

    def post(self, request, pk):
        event = publish_event(user=request.user, event_id=pk)
        return Response(OrganiserEventSerializer(event).data)


class OrganiserEventPostponeView(APIView):
    permission_classes = [IsOrganiser]

    def post(self, request, pk):
        event = get_owned_event(user=request.user, event_id=pk)
        serializer = PostponeEventSerializer(
            data=request.data,
            context={"event": event},
        )
        serializer.is_valid(raise_exception=True)
        event = postpone_event(
            user=request.user,
            event_id=pk,
            changes=serializer.validated_data,
        )
        return Response(OrganiserEventSerializer(event).data)


class OrganiserEventCancelView(APIView):
    permission_classes = [IsOrganiser]

    def post(self, request, pk):
        event = cancel_event(user=request.user, event_id=pk)
        return Response(OrganiserEventSerializer(event).data)


class OrganiserTicketCategoryListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = OrganiserTicketCategorySerializer

    def get_event(self):
        return get_owned_event(user=self.request.user, event_id=self.kwargs["pk"])

    def get_queryset(self):
        return TicketCategory.objects.filter(event=self.get_event()).order_by("id")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["event"] = self.get_event()
        return context

    def perform_create(self, serializer):
        serializer.save(event=self.get_event(), created_at=timezone.now())


class OrganiserTicketCategoryDetailView(generics.UpdateAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = OrganiserTicketCategorySerializer
    http_method_names = ["patch", "head", "options"]

    def get_queryset(self):
        return TicketCategory.objects.filter(
            event__organiser_id=self.request.user.pk
        ).select_related("event")

    def perform_update(self, serializer):
        update_ticket_category(serializer)


class OrganiserGenerateEventSeatsView(APIView):
    permission_classes = [IsOrganiser]

    def post(self, request, pk):
        event_seats = generate_event_seats(user=request.user, event_id=pk)
        return Response(
            EventSeatMapSerializer(event_seats, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class OrganiserEventSeatListView(generics.ListAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = EventSeatMapSerializer

    def get_queryset(self):
        event = get_owned_event(user=self.request.user, event_id=self.kwargs["pk"])
        return get_event_seat_map(event.pk)


class OrganiserEventSeatUpdateView(APIView):
    permission_classes = [IsOrganiser]

    def patch(self, request, pk, event_seat_id):
        serializer = EventSeatStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event_seat = update_event_seat(
            user=request.user,
            event_id=pk,
            event_seat_id=event_seat_id,
            new_status=serializer.validated_data["status"],
        )
        return Response(EventSeatMapSerializer(event_seat).data)


class OrganiserStaffLookupView(generics.ListAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = OrganiserStaffLookupSerializer

    def get_queryset(self):
        return User.objects.filter(
            is_active=True,
            role__name__iexact="BOOKING_STAFF",
        ).order_by("first_name", "last_name", "id")


class OrganiserEventStaffListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsOrganiser]
    serializer_class = EventStaffSerializer

    def get_event(self):
        return get_owned_event(user=self.request.user, event_id=self.kwargs["pk"])

    def get_queryset(self):
        return get_event_staff(self.get_event().pk)

    def create(self, request, *args, **kwargs):
        event = self.get_event()
        serializer = EventStaffAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignment = assign_event_staff(
            user=request.user,
            event_id=event.pk,
            staff=serializer.validated_data["staff"],
        )
        return Response(
            EventStaffSerializer(assignment).data,
            status=status.HTTP_201_CREATED,
        )


class OrganiserEventStaffDeleteView(APIView):
    permission_classes = [IsOrganiser]

    def delete(self, request, pk, staff_id):
        remove_event_staff(
            user=request.user,
            event_id=pk,
            staff_id=staff_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
