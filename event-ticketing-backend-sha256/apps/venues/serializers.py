from rest_framework import serializers

from apps.venues.models import Section, Seat, Venue


class VenueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venue
        fields = [
            "id",
            "name",
            "address",
            "city",
            "state",
            "country",
            "postal_code",
            "total_capacity",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_total_capacity(self, value):
        if self.instance:
            section_capacity = sum(
                self.instance.sections.values_list("capacity", flat=True)
            )
            if value < section_capacity:
                raise serializers.ValidationError(
                    "Capacity cannot be less than the combined section capacity."
                )
        return value


class SectionSerializer(serializers.ModelSerializer):
    venue_id = serializers.IntegerField(source="venue.id", read_only=True)
    section_type = serializers.ChoiceField(
        choices=["VIP", "PREMIUM", "GENERAL"]
    )

    class Meta:
        model = Section
        fields = ["id", "venue_id", "name", "section_type", "capacity", "created_at"]
        read_only_fields = ["id", "venue_id", "created_at"]


class SeatSerializer(serializers.ModelSerializer):
    section_id = serializers.IntegerField(source="section.id", read_only=True)
    seat_type = serializers.ChoiceField(
        choices=["STANDARD", "PREMIUM", "VIP", "ACCESSIBLE"]
    )

    class Meta:
        model = Seat
        fields = [
            "id",
            "section_id",
            "row_label",
            "seat_number",
            "seat_type",
            "is_accessible",
            "is_blocked",
        ]
        read_only_fields = ["id", "section_id"]

    def validate(self, attrs):
        if self.instance:
            row_label = attrs.get("row_label", self.instance.row_label)
            seat_number = attrs.get("seat_number", self.instance.seat_number)
            if Seat.objects.filter(
                section=self.instance.section,
                row_label=row_label,
                seat_number=seat_number,
            ).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError(
                    "A seat already exists at this row and number."
                )
        return attrs


class SeatRowBatchSerializer(serializers.Serializer):
    row_label = serializers.CharField(max_length=10)
    seat_numbers = serializers.ListField(
        child=serializers.CharField(max_length=10),
        allow_empty=False,
    )
    seat_type = serializers.ChoiceField(
        choices=["STANDARD", "PREMIUM", "VIP", "ACCESSIBLE"]
    )
    is_accessible = serializers.BooleanField(default=False)

    def validate_seat_numbers(self, values):
        if len(values) != len(set(values)):
            raise serializers.ValidationError("Seat numbers must be unique per row.")
        return values


class BulkSeatCreationSerializer(serializers.Serializer):
    rows = SeatRowBatchSerializer(many=True, allow_empty=False)

    def validate_rows(self, rows):
        row_labels = [row["row_label"] for row in rows]
        if len(row_labels) != len(set(row_labels)):
            raise serializers.ValidationError("Row labels must be unique.")
        return rows


class SectionSeatLayoutSerializer(SectionSerializer):
    seats = SeatSerializer(many=True, read_only=True)

    class Meta(SectionSerializer.Meta):
        fields = SectionSerializer.Meta.fields + ["seats"]


class VenueSeatLayoutSerializer(VenueSerializer):
    sections = SectionSeatLayoutSerializer(many=True, read_only=True)

    class Meta(VenueSerializer.Meta):
        fields = VenueSerializer.Meta.fields + ["sections"]
