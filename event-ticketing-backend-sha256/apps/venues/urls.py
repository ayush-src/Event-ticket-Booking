from django.urls import path

from apps.venues.views import (
    SectionSeatBulkCreateView,
    VenueDetailView,
    VenueListCreateView,
    VenueSeatDetailView,
    VenueSeatLayoutView,
    VenueSectionListCreateView,
)

urlpatterns = [
    path("venues/", VenueListCreateView.as_view(), name="venue-list"),
    path("venues/<int:pk>/", VenueDetailView.as_view(), name="venue-detail"),
    path(
        "venues/<int:venue_id>/sections/",
        VenueSectionListCreateView.as_view(),
        name="venue-sections",
    ),
    path(
        "sections/<int:section_id>/seats/bulk/",
        SectionSeatBulkCreateView.as_view(),
        name="section-seats-bulk",
    ),
    path(
        "venues/<int:pk>/seat-layout/",
        VenueSeatLayoutView.as_view(),
        name="venue-seat-layout",
    ),
    path("seats/<int:pk>/", VenueSeatDetailView.as_view(), name="venue-seat-detail"),
]
