from django.apps import AppConfig
from pathlib import Path
import json
from django.conf import settings


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = 'accounts'

    def ready(self):
        snapshot_path = Path(settings.BASE_DIR) / "runtime_snapshot.json"

        payload = {
            "service": "MYUZIFY-backend-drf",
            "port": 8000,
            "database_engine": settings.DATABASES["default"]["ENGINE"],
            "auth_model": settings.AUTH_USER_MODEL,
            "endpoints": [
                "POST /api/auth/register/",
                "POST /api/auth/login/",
                "POST /api/auth/refresh/",
                "POST /api/auth/forgot-password/",
                "GET|PATCH /api/auth/profile/",
            ]

        }
        with snapshot_path.open("w", encoding="utf-8") as fp:
            json.dump(payload, fp, indent=2)

