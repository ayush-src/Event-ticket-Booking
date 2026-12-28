from django.utils import timezone
from rest_framework import serializers

from apps.bookings.models import Booking, BookingSeat
from apps.events.models import (
    Event,
    EventCategory,
    EventSeat,
    EventStaff,
    TicketCategory,
)
from apps.users.models import User
from apps.venues.models import Venue


class EventCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = EventCategory
        fields = ["id", "name", "description"]


class EventVenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = ["id", "name", "address", "city", "state", "country", "postal_code"]


class TicketCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketCategory
        fields = [
            "id",
            "name",
            "description",
            "base_price",
            "total_quantity",
            "sale_start",
            "sale_end",
        ]


class EventListSerializer(serializers.ModelSerializer):
    category = EventCategorySerializer(read_only=True)
    venue = EventVenueSerializer(read_only=True)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "banner_image",
            "start_datetime",
            "end_datetime",
            "category",
            "venue",
        ]


class EventDetailSerializer(EventListSerializer):
    ticket_categories = TicketCategorySerializer(many=True, read_only=True)

    class Meta(EventListSerializer.Meta):
        fields = EventListSerializer.Meta.fields + [
            "booking_start",
            "booking_end",
            "ticket_categories",
        ]


class OrganiserEventSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        source="category",
        queryset=EventCategory.objects.all(),
    )
    venue_id = serializers.PrimaryKeyRelatedField(
        source="venue",
        queryset=Venue.objects.all(),
    )

    class Meta:
        model = Event
        fields = [
            "id",
            "category_id",
            "venue_id",
            "title",
            "description",
            "banner_image",
            "start_datetime",
            "end_datetime",
            "booking_start",
            "booking_end",
            "status",
            "published_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "published_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        instance = self.instance
        start = attrs.get("start_datetime", getattr(instance, "start_datetime", None))
        end = attrs.get("end_datetime", getattr(instance, "end_datetime", None))
        booking_start = attrs.get(
            "booking_start", getattr(instance, "booking_start", None)
        )
        booking_end = attrs.get("booking_end", getattr(instance, "booking_end", None))

        if start and end and end <= start:
            raise serializers.ValidationError(
                {"end_datetime": "The event must end after it starts."}
            )
        if booking_start and booking_end and booking_end <= booking_start:
            raise serializers.ValidationError(
                {"booking_end": "Booking must end after it starts."}
            )
        if start and booking_end and booking_end > start:
            raise serializers.ValidationError(
                {"booking_end": "Booking must end no later than the event start."}
            )
        if instance and instance.status == "PUBLISHED":
            protected_fields = {
                "start_datetime",
                "end_datetime",
                "booking_start",
                "booking_end",
                "venue",
            }
            if protected_fields.intersection(attrs):
                raise serializers.ValidationError(
                    "Use the postpone action to change a published event's schedule "
                    "or venue."
                )
        if (
            start
            and start <= timezone.now()
            and (not instance or instance.status in {"DRAFT", "POSTPONED"})
        ):
            raise serializers.ValidationError(
                {"start_datetime": "A draft event must start in the future."}
            )
        return attrs


class PostponeEventSerializer(serializers.Serializer):
    start_datetime = serializers.DateTimeField()
    end_datetime = serializers.DateTimeField()
    booking_start = serializers.DateTimeField(required=False)
    booking_end = serializers.DateTimeField(required=False)

    def validate(self, attrs):
        if attrs["start_datetime"] <= timezone.now():
            raise serializers.ValidationError(
                {"start_datetime": "The new event date must be in the future."}
            )
        if attrs["end_datetime"] <= attrs["start_datetime"]:
            raise serializers.ValidationError(
                {"end_datetime": "The event must end after it starts."}
            )
        event = self.context["event"]
        booking_start = attrs.get("booking_start", event.booking_start)
        booking_end = attrs.get("booking_end", event.booking_end)
        if booking_end <= booking_start:
            raise serializers.ValidationError(
                {"booking_end": "Booking must end after it starts."}
            )
        if booking_end <= timezone.now():
            raise serializers.ValidationError(
                {"booking_end": "The new booking window must end in the future."}
            )
        if booking_end > attrs["start_datetime"]:
            raise serializers.ValidationError(
                {"booking_end": "Booking must end no later than the new event start."}
            )
        attrs["booking_start"] = booking_start
        attrs["booking_end"] = booking_end
        return attrs


class OrganiserTicketCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketCategory
        fields = [
            "id",
            "name",
            "description",
            "base_price",
            "total_quantity",
            "sale_start",
            "sale_end",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        instance = self.instance
        start = attrs.get("sale_start", getattr(instance, "sale_start", None))
        end = attrs.get("sale_end", getattr(instance, "sale_end", None))
        if start and end and end <= start:
            raise serializers.ValidationError(
                {"sale_end": "Ticket sales must end after they start."}
            )
        name = attrs.get("name")
        event = self.context.get("event") or getattr(instance, "event", None)
        sale_start = attrs.get("sale_start", getattr(instance, "sale_start", None))
        sale_end = attrs.get("sale_end", getattr(instance, "sale_end", None))
        if event and sale_start and sale_start < event.booking_start:
            raise serializers.ValidationError(
                {"sale_start": "Ticket sales cannot start before event booking opens."}
            )
        if event and sale_end and sale_end > event.booking_end:
            raise serializers.ValidationError(
                {"sale_end": "Ticket sales cannot continue after event booking closes."}
            )
        category_name = name or getattr(instance, "name", "")
        quantity = attrs.get(
            "total_quantity",
            getattr(instance, "total_quantity", None),
        )
        if event and category_name and quantity is not None:
            inventory_count = EventSeat.objects.filter(
                event=event,
                seat__section__section_type__iexact=category_name,
            ).count()
            if quantity < inventory_count:
                raise serializers.ValidationError(
                    {
                        "total_quantity": (
                            "Quantity cannot be lower than the event's generated "
                            "seat inventory for this category."
                        )
                    }
                )
            confirmed_booking_ids = Booking.objects.filter(
                event=event,
                status="CONFIRMED",
            ).values_list("id", flat=True)
            sold_count = BookingSeat.objects.filter(
                booking_id__in=confirmed_booking_ids,
                ticket_category_id=getattr(instance, "pk", None),
            ).count() if instance else 0
            if quantity < sold_count:
                raise serializers.ValidationError(
                    {"total_quantity": "Quantity cannot be lower than tickets sold."}
                )
        if instance and name and name.upper() != instance.name.upper():
            if EventSeat.objects.filter(event=instance.event).exists():
                raise serializers.ValidationError(
                    {"name": "A category name cannot change after seat generation."}
                )
        if name and event:
            queryset = TicketCategory.objects.filter(event=event, name__iexact=name)
            if instance:
                queryset = queryset.exclude(pk=instance.pk)
            if queryset.exists():
                raise serializers.ValidationError(
                    {"name": "This event already has a ticket category with that name."}
                )
        return attrs


class EventStaffAssignmentSerializer(serializers.Serializer):
    staff_id = serializers.PrimaryKeyRelatedField(
        source="staff",
        queryset=User.objects.filter(
            is_active=True,
            role__name__iexact="BOOKING_STAFF",
        ),
    )


class EventStaffSerializer(serializers.ModelSerializer):
    staff_id = serializers.IntegerField(source="staff.id", read_only=True)
    username = serializers.CharField(source="staff.username", read_only=True)
    email = serializers.EmailField(source="staff.email", read_only=True)

    class Meta:
        model = EventStaff
        fields = ["id", "staff_id", "username", "email", "assigned_at", "is_active"]


class OrganiserStaffLookupSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]


class EventSeatMapSerializer(serializers.ModelSerializer):
    event_seat_id = serializers.IntegerField(source="id", read_only=True)
    section = serializers.CharField(source="seat.section.name", read_only=True)
    section_type = serializers.CharField(
        source="seat.section.section_type",
        read_only=True,
    )
    row_label = serializers.CharField(source="seat.row_label", read_only=True)
    seat_number = serializers.CharField(source="seat.seat_number", read_only=True)
    seat_type = serializers.CharField(source="seat.seat_type", read_only=True)
    is_accessible = serializers.BooleanField(
        source="seat.is_accessible",
        read_only=True,
    )
    status = serializers.SerializerMethodField()

    class Meta:
        model = EventSeat
        fields = [
            "event_seat_id",
            "section",
            "section_type",
            "row_label",
            "seat_number",
            "seat_type",
            "is_accessible",
            "status",
            "current_price",
        ]

    def get_status(self, obj):
        if obj.seat.is_blocked:
            return "BLOCKED"
        return obj.status


class EventSeatStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["AVAILABLE", "BLOCKED"])


class SeatSuggestionQuerySerializer(serializers.Serializer):
    section_type = serializers.ChoiceField(
        choices=["VIP", "PREMIUM", "GENERAL"],
        required=False,
    )
    seat_type = serializers.ChoiceField(
        choices=["STANDARD", "PREMIUM", "VIP", "ACCESSIBLE"],
        required=False,
    )
    accessible = serializers.BooleanField(required=False)
    max_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=False,
    )
