from django.urls import path
from .views import *

urlpatterns = [
    path("artists/", ArtistListCreateView.as_view(), name="artist-list"),
    path("artists/<int:pk>/", ArtistDetailView.as_view(), name="artist-detail"),
    path("tracks/", TrackListCreateView.as_view(), name="track-list"),
    path("tracks/<int:pk>/play/", TrackPlayView.as_view(), name="track-play"),
    path("tracks/<int:pk>/like/", ToggleLikeTrackView.as_view(), name="track-toggle-like"),
    path("liked/", LikedTracksView.as_view(), name="liked-tracks"),
    path("playlists/", PlaylistListCreateView.as_view(), name="playlist-list"),
    path("playlists/<int:pk>/", PlaylistDetailView.as_view(), name="playlist-detail"),
    path("playlists/<int:pk>/tracks/", PlaylistAddTrackView.as_view(), name="playlist-add-track"),
    path(
        "playlists/<int:pk>/tracks/<int:track_id>/",
        PlaylistRemoveTrackView.as_view(),
        name="playlist-remove-track",
    ),
    path("search/", SearchView.as_view(), name="music-search"),
]