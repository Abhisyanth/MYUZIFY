from pathlib import Path
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from music.models import Artist, Track

TRACKS = [
    {
        "title": "Hazy After Hours",
        "artist": "Alejandro Magana (A. M.)",
        "genre": "Electronica",
        "audio": "hazy-after-hours.mp3",
        "cover": "hazy_after_hours.jpg",
        "duration": 127,
    },
    {
        "title": "Deep Urban",
        "artist": "Eugenio Mininni",
        "genre": "Tech House",
        "audio": "deep-urban.mp3",
        "cover": "deep_urban.jpg",
        "duration": 289,
    },
    {
        "title": "Sleepy Cat",
        "artist": "Alejandro Magana (A. M.)",
        "genre": "Chillout",
        "audio": "sleepy-cat.mp3",
        "cover": "lo-fi_desk_rain.jpg",
        "duration": 119,
    },
    {
        "title": "C.B.P.D.",
        "artist": "Arulo",
        "genre": "Trap",
        "audio": "cbpd.mp3",
        "cover": "cbpd.jpg",
        "duration": 99,
    },
    {
        "title": "Serene View",
        "artist": "Arulo",
        "genre": "Ambient",
        "audio": "serene-view.mp3",
        "cover": "serene_view.jpg",
        "duration": 114,
    },
    {
        "title": "Gimme that Groove!",
        "artist": "Michael Ramir C.",
        "genre": "Funk",
        "audio": "gimme-that-groove.mp3",
        "cover": "gimme_that_groove.jpg",
        "duration": 88,
    },
]


class Command(BaseCommand):
    help = "Seed initial MYUZIFY artists and tracks from media/seed_temp and media/cover_images"

    def handle(self, *args, **options):
        base_media = Path(settings.MEDIA_ROOT)
        audio_dir = base_media / "seed_temp"
        cover_dir = base_media / "cover_images"

        for item in TRACKS:
            artist, _ = Artist.objects.get_or_create(name=item["artist"])
            track, created = Track.objects.get_or_create(
                title=item["title"],
                artist=artist,
                defaults={
                    "genre": item["genre"],
                    "duration_seconds": item["duration"],
                },
            )

            audio_path = audio_dir / item["audio"]
            if audio_path.exists() and not track.audio_file:
                with audio_path.open("rb") as f:
                    track.audio_file.save(item["audio"], File(f), save=False)

            cover_path = cover_dir / item["cover"]
            if cover_path.exists() and not track.cover_image:
                with cover_path.open("rb") as f:
                    track.cover_image.save(item["cover"], File(f), save=False)

            track.save()
            status_label = "Created" if created else "Updated"
            self.stdout.write(self.style.SUCCESS(f"{status_label}: {track}"))