from django.apps import AppConfig
from django.conf import settings
from pathlib import Path
import json


class WebConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = 'web'

    def ready(self):
        snapshot_path = Path(settings.BASE_DIR) / "runtime_snapshot.json"
        payload = {
            "service": "MYUZIFY-frontend-bff",
            "port": 8001,
            "backend_api_base": "http://127.0.0.1:8000/api/auth",
            "theme": {
                "background": "#080C14",
                "sidebar_player": "#05080F",
                "surface": "#111A2B",
                "accent": "#1E56A0",
            },
            "album_feature_enabled": False
        }

        with snapshot_path.open("w", encoding="utf-8") as fp:
            json.dump(payload, fp, indent=2)
