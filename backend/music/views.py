from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import *
from .serializers import *

def _liked_ids_for_user(user):
    if not user or not user.is_authenticated:
        return set()
    return set(LikedTrack.objects.filter(user = user).values_list("track_id", flat=True))

class ArtistListCreateView(generics.ListCreateAPIView):
    queryset = Artist.objects.all()
    serializer_class = ArtistSerializer
    permission_classes = [permissions.IsAuthenticated]

class ArtistDetailView(generics.RetrieveAPIView):
    queryset = Artist.objects.all()
    serializer_class = ArtistSerializer
    permission_classes = [permissions.IsAuthenticated]

class TrackListCreateView(generics.ListCreateAPIView):
    serializer_class = TrackSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = Track.objects.select_related("artist")
        q = self.request.query_params.get("q", "").strip()
        genre = self.request.query_params.get("genre", "").strip()

        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(artist__name__icontains=q)
                | Q(genre__icontains=q)
            )

        if genre:
            qs = qs.filter(genre__iexact = genre)
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["liked_track_ids"] = _liked_ids_for_user(self.request.user)
        return ctx

class TrackPlayView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        track = get_object_or_404(Track.objects.select_related("artist"), pk=pk)
        Track.objects.filter(pk=track.pk).update(play_count=F("play_count") + 1)
        track.refresh_from_db(fields=["play_count"])
        audio_url = None

        if track.audio_file:
            audio_url = request.build_absolute_uri(track.audio_file.url)
        is_liked = LikedTrack.objects.filter(
            user = request.user,
            track = track
        ).exists()

        cover_url = None
        if track.cover_image:
            cover_url = request.build_absolute_uri(track.cover_image.url)

        return Response(
            {
                "id" : track.id,
                "title": track.title,
                "artist_name": track.artist.name,
                "audio_url": audio_url,
                "cover_url": cover_url,
                "play_count": track.play_count,
                "is_liked": is_liked
            }
        )

class ToggleLikeTrackView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        track = get_object_or_404(Track, pk = pk)
        existing = LikedTrack.objects.filter(user=request.user, track=track)

        if existing.exists():
            existing.delete()
            liked = False

        else:
            LikedTrack.objects.create(
                user = request.user,
                track = track
            )
            liked = True
        return Response({"track_id" : track.id, "is_liked" : liked})

class LikedTracksView(generics.ListAPIView):
    serializer_class = LikedTrackSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return LikedTrack.objects.filter(
            user = self.request.user
        ). select_related (
            "track__artist"
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["liked_track_ids"] = _liked_ids_for_user(self.request.user)
        return ctx 

class PlaylistListCreateView(generics.ListCreateAPIView):
    serializer_class = PlaylistSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return (
            Playlist.objects.filter(Q(owner=self.request.user) | Q(is_public=True)).select_related("owner")
            .prefetch_related("playlist_tracks__track__artist").distinct()
        )

    def perform_create(self, serializer):
        serializer.save(owner = self.request.user)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["liked_track_ids"] = _liked_ids_for_user(self.request.user)
        return ctx

class PlaylistDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PlaylistSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return (
            Playlist.objects.filter(Q(owner=self.request.user) | Q(is_public=True))
            .select_related("owner")
            .prefetch_related("playlist_tracks__track__artist")
        )

    def perform_update(self, serializer):
        if serializer.instance.owner != self.request.user:
            raise PermissionDenied("You can only edit your own playlists")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.owner != self.request.user:
            raise PermissionDenied("You can only delete your own playlists.")
        instance.delete()

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["liked_track_ids"] = _liked_ids_for_user(self.request.user)
        return ctx

class PlaylistAddTrackView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        playlist = get_object_or_404(Playlist, pk=pk, owner=request.user)
        track_id = request.data.get("track_id")
        if not track_id:
            return Response(
                {"detail": "track_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        track = get_object_or_404(Track, pk=track_id)
        next_pos = playlist.playlist_tracks.count()
        _, created = PlaylistTrack.objects.get_or_create(
            playlist=playlist, track=track, defaults={"position": next_pos}
        )
        if not created:
            return Response(
                {"detail": "Track already in playlist."},
                status=status.HTTP_200_OK,
            )
        ctx = {"request": request, "liked_track_ids": _liked_ids_for_user(request.user)}
        return Response(
            PlaylistSerializer(playlist, context=ctx).data,
            status=status.HTTP_201_CREATED,
        )

class PlaylistRemoveTrackView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk, track_id):
        playlist = get_object_or_404(Playlist, pk=pk, owner=request.user)
        deleted, _ = PlaylistTrack.objects.filter(
            playlist=playlist, track_id=track_id
        ).delete()
        if not deleted:
            return Response(
                {"detail": "Track not found in playlist."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

class SearchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if not q:
            return Response({"tracks": [], "artists": [], "playlists": []})

        tracks = Track.objects.select_related("artist").filter(
            Q(title__icontains=q)
            | Q(artist__name__icontains=q)
            | Q(genre__icontains=q)
        )[:20]

        artists = Artist.objects.filter(
            Q(name__icontains=q) | Q(bio__icontains=q)
        )[:10]

        playlists = (
            Playlist.objects.filter(Q(owner=request.user) | Q(is_public=True))
            .filter(Q(name__icontains=q) | Q(description__icontains=q))
            .distinct()[:10]
        )

        ctx = {"request": request, "liked_track_ids": _liked_ids_for_user(request.user)}
        return Response(
            {
                "tracks": TrackSerializer(tracks, many=True, context=ctx).data,
                "artists": ArtistSerializer(artists, many=True, context=ctx).data,
                "playlists": PlaylistSerializer(playlists, many=True, context=ctx).data,
            }
        )
