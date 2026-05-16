from django.urls import path

from .views import (
    ApiRootView,
    ShortlistListView,
    VenueDetailView,
    VenueListView,
    VenueSearchStartView,
    VenueSearchStatusView,
    VenueShortlistView,
)

app_name = "venues"

urlpatterns = [
    path("", ApiRootView.as_view(), name="api-root"),
    path("venues/", VenueListView.as_view(), name="venue-list"),
    path("venues/search/", VenueSearchStartView.as_view(), name="venue-search-start"),
    path(
        "venues/search/<uuid:job_id>/",
        VenueSearchStatusView.as_view(),
        name="venue-search-status",
    ),
    path("venues/<int:pk>/", VenueDetailView.as_view(), name="venue-detail"),
    path(
        "venues/<int:pk>/shortlist/",
        VenueShortlistView.as_view(),
        name="venue-shortlist",
    ),
    path("shortlist/", ShortlistListView.as_view(), name="shortlist-list"),
]
