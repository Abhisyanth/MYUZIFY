from rest_framework import serializers
from .models import *

class ArtistSerializer(serializers.ModelSerializer):
    track_count = serializers.IntegerField(source = "tracks.count", read_only = True)

    class Meta:
        model = Artist
        fields = ["id", 
                  "name", 
                  "bio", 
                  "image", 
                  "track_count", 
                  "created_at"
                  ]

class TrackSerializer(serializers.ModelSerializer):
    artist_name = serializers.CharField(source = "artist.name", read_only = True)
    audio_url = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    cover_url = serializers.SerializerMethodField()
    artist_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Track
        fields = [
            "id",
            "title",
            "artist",
            "artist_name",
            "artist_image_url",
            "genre",
            "audio_file",
            "audio_url",
            "cover_image",
            "cover_url",
            "duration_seconds",
            "play_count",
            "is_liked",
            "created_at",
        ]
        read_only_fields = ["play_count", "created_at"]

    def get_artist_image_url(self, obj):
        artist = getattr(obj, "artist", None)
        if not artist or not getattr(artist, "image", None):
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(artist.image.url) if request else artist.image.url    

    def get_audio_url(self,obj):
        if not obj.audio_file:
            return None
        request = self.context.get("request")
        url = obj.audio_file.url
        return request.build_absolute_uri(url) if request else url

    def get_is_liked(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        liked_ids = self.context.get("liked_track_ids")
        if liked_ids is not None:
            return obj.id in liked_ids
        return LikedTrack.objects.filter(user=user, track=obj).exists()

    def get_cover_url(self, obj):
        if not obj.cover_image:
            return None
        request = self.context.get("request")
        url = obj.cover_image.url
        return request.build_absolute_uri(url) if request else url

class LikedTrackSerializer(serializers.ModelSerializer):
    track = TrackSerializer(read_only=True)

    class Meta:
        model = LikedTrack
        fields = ["id", "track", "liked_at"]

class PlaylistTrackSerializer(serializers.ModelSerializer):
    track = TrackSerializer(read_only = True)

    class Meta:
        model = PlaylistTrack
        fields = ["id", "track", "position", "added_at"]

class PlaylistSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source = "owner.username", read_only = True)
    tracks_detail = PlaylistTrackSerializer(
        source = "playlist_tracks", many = True, read_only = True
    )
    track_count = serializers.IntegerField(source = "tracks.count", read_only = True)
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = Playlist
        fields = [
            "id",
            "name",
            "description",
            "cover_image",
            "cover_url",
            "is_public",
            "owner",
            "owner_username",
            "track_count",
            "tracks_detail",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["owner", "created_at", "updated_at"]

    def get_cover_url(self, obj):
        if not obj.cover_image:
            return None
        request = self.context.get("request")
        url = obj.cover_image.url
        return request.build_absolute_uri(url) if request else url