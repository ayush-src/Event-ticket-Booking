from apps.venues.models import Venue


def venue_queryset():
    return Venue.objects.prefetch_related("sections__seats").order_by("id")
