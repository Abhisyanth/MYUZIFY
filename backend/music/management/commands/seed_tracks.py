from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from music.models import Artist, Track


NEW_TRACKS = [
    # Arulo
    ("Deep House", "Arulo", "House", "deep-house-arulo.mp3", 0),
    ("Electro Dreams", "Arulo", "Electronic", "electro-dreams-arulo.mp3", 0),
    ("Loner", "Arulo", "Electronic", "loner-arulo.mp3", 0),
    ("Winter Breeze", "Arulo", "Ambient", "winter-breeze-arulo.mp3", 0),
    # Alejandro Magana (A. M.)
    ("Deep Meditation", "Alejandro Magana (A. M.)", "Ambient", "deep-meditation-alejandro magana.mp3", 0),
    ("Forest Treasure", "Alejandro Magana (A. M.)", "Ambient", "forest-treasure-alejandro magana.mp3", 0),
    ("Kodama Night Town", "Alejandro Magana (A. M.)", "Electronic", "kodama-night-town-alegandro magana.mp3", 0),
    ("Spirit in the Woods", "Alejandro Magana (A. M.)", "Ambient", "spirit-in-the-woods-alejandro magana.mp3", 0),
    # Eugenio Mininni
    ("Cancion de Crystal", "Eugenio Mininni", "Instrumental", "cancion-de-crystal-eugenio mininni.mp3", 0),
    ("Drawing the Sky", "Eugenio Mininni", "Ambient", "drawing-the-sky-eugenio mininni.mp3", 0),
    ("Sun and His Daughter", "Eugenio Mininni", "Ambient", "sun-and-his-daughter-eugenio mininni.mp3", 0),
    ("The Farewell", "Eugenio Mininni", "Instrumental", "the-farewell-eugenio mininni.mp3", 0),
    # Arulo (+1 -> 7 total)
    ("Follow Me Home", "Arulo", "Electronic", "follow-me-home-arulo.mp3", 0),
    # Alejandro Magana (A. M.) (+1 -> 7 total)
    ("Valley Sunset", "Alejandro Magana (A. M.)", "Ambient", "valley-sunset-alejandro magana.mp3", 0),
    # Eugenio Mininni (+2 -> 7 total)
    ("Feedback Dreams", "Eugenio Mininni", "Ambient", "feedback-dreams-eugenio mininni.mp3", 0),
    ("Goats", "Eugenio Mininni", "Instrumental", "goats-eugenio mininni.mp3", 0),
    # Michael Ramir C. (+6 -> 7 total)
    ("Forever in My Heart", "Michael Ramir C.", "Instrumental", "forever-in-my-heart-michael ramir c.mp3", 0),
    ("Happy Home", "Michael Ramir C.", "Pop", "happy-home-michael ramir c.mp3", 0),
    ("I Believe in Us", "Michael Ramir C.", "Pop", "i-believe-in-us-michael ramir c.mp3", 0),
    ("Just Keep Walking", "Michael Ramir C.", "Electronic", "just-keep-walking-michael ramir c.mp3", 0),
    ("Tears of Joy", "Michael Ramir C.", "Instrumental", "tears-of-joy-michael ramir c.mp3", 0),
    ("Unforgiven", "Michael Ramir C.", "Instrumental", "unforgiven-micheal ramir.mp3", 0)
]

RENAMED_EXISTING = {
    "tracks/audio/cbpd.mp3": "tracks/audio/cbpd-arulo.mp3",
    "tracks/audio/deep-urban.mp3": "tracks/audio/deep-urban-eugenio mininni.mp3",
    "tracks/audio/gimme-that-groove.mp3": "tracks/audio/gimme-that-groove-michael ramir c.mp3",
    "tracks/audio/hazy-after-hours.mp3": "tracks/audio/hazy-after-hours-alejandro magana.mp3",
    "tracks/audio/serene-view.mp3": "tracks/audio/serene-view-arulo.mp3",
    "tracks/audio/sleepy-cat.mp3": "tracks/audio/sleepy-cat-alejandro magana.mp3",
}


class Command(BaseCommand):
    help = "Sync renamed existing tracks and seed the 12 new MYUZIFY tracks."

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)

        # 1. Update existing DB rows if their files were renamed on disk
        for old_rel, new_rel in RENAMED_EXISTING.items():
            if (media_root / new_rel).exists():
                updated = Track.objects.filter(audio_file=old_rel).update(audio_file=new_rel)
                if updated:
                    self.stdout.write(f"Updated {updated} track(s): {old_rel} -> {new_rel}")

        # 2. Seed new tracks
        created_count = 0
        for title, artist_name, genre, filename, duration in NEW_TRACKS:
            rel_path = f"tracks/audio/{filename}"
            if not (media_root / rel_path).exists():
                self.stdout.write(self.style.WARNING(f"Missing on disk, skipped: {rel_path}"))
                continue

            artist, _ = Artist.objects.get_or_create(name=artist_name)
            track, created = Track.objects.get_or_create(
                title=title,
                artist=artist,
                defaults={
                    "genre": genre,
                    "audio_file": rel_path,
                    "duration_seconds": duration,
                },
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"Created: {track}"))

        self.stdout.write(self.style.SUCCESS(f"Done. New tracks created: {created_count}, total tracks: {Track.objects.count()}"))