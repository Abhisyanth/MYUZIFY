from django.db import models
from django.conf import settings

# Create your models here.
class Artist(models.Model):
    name = models.CharField(max_length=100)
    bio = models.TextField(blank=True, default="")
    image = models.FileField(upload_to="artists/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

class Track(models.Model):
    title = models.CharField(max_length=100)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name="tracks")
    genre = models.CharField(max_length=80, blank=True, default="")
    audio_file = models.FileField(upload_to="tracks/audio/", blank=True, null=True)
    cover_image = models.ImageField(upload_to="tracks/covers/", blank=True, null=True)
    duration_seconds = models.PositiveIntegerField(default=0)
    play_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.artist.name}"

class LikedTrack(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="liked_tracks"
    )
    track = models.ForeignKey(
        Track, on_delete=models.CASCADE, related_name="likes"
    )
    liked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-liked_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "track"], name="unique_liked_track_per_user"
            )
        ]

    def __str__(self):
        return f"{self.user} ♥ {self.track.title}"

class Playlist(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="playlists"
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    cover_image = models.ImageField(
        upload_to="playlists/covers/", blank=True, null=True
    )
    is_public = models.BooleanField(default=False)
    tracks = models.ManyToManyField(
        Track, through="PlaylistTrack", related_name="playlists",
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.name} ({self.owner})"

class PlaylistTrack(models.Model):
    playlist = models.ForeignKey(
        Playlist, on_delete=models.CASCADE, related_name="playlist_tracks"
    )
    track = models.ForeignKey(Track, on_delete=models.CASCADE)
    position = models.PositiveIntegerField(default=0)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "added_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["playlist", "track"], name="unique_track_per_playlist"
            )
        ]

    def __str__(self):
        return f"{self.playlist.name} -> {self.track.title}"

