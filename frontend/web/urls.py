from django.urls import path
from .views import *

urlpatterns = [
    path("", auth_view, name="auth"),
    path("logout/", logout_view, name="logout"),
    path("dashboard/", music_dashboard_view, name="music_dashboard"),
    path("music/tracks/<int:track_id>/play/", play_track_view, name="play_track"),
    path("music/tracks/<int:track_id>/like/", toggle_like_view, name="toggle_like"),
    path("music/liked/", liked_songs_view, name="liked_songs"),
    path("music/playlists/", playlists_view, name="playlists"),
    path("music/playlists/<int:playlist_id>/", playlists_view, name="playlist_detail"),
    path("music/songs/", all_songs_view, name="all_songs"),
]