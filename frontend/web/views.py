from django.shortcuts import redirect, render
import requests
from django.http import JsonResponse

AUTH_API_BASE = "http://127.0.0.1:8000/api/auth"
MUSIC_API_BASE = "http://127.0.0.1:8000/api/music"


def _auth_headers(request):
    token = request.session.get("access_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def _format_api_error(resp):
    try:
        data = resp.json()
    except ValueError:
        return resp.text.strip() or f"Request failed ({resp.status_code})."

    if isinstance(data, dict):
        messages = []
        for field, value in data.items():
            items = value if isinstance(value, list) else [value]
            text = " ".join(str(v) for v in items)
            if field in ("detail", "error", "non_field_errors"):
                messages.append(text)
            else:
                messages.append(f"{field.replace('_', ' ').capitalize()}: {text}")
        return " • ".join(messages) if messages else f"Request failed ({resp.status_code})."

    if isinstance(data, list):
        return " • ".join(str(v) for v in data)

    return str(data)


def _extract_list(resp):
    if resp.status_code != 200:
        return []
    data = resp.json()
    if isinstance(data, dict):
        return data.get("results", [])
    return data if isinstance(data, list) else []


def _get_profile(request):
    resp = requests.get(f"{AUTH_API_BASE}/profile/", headers=_auth_headers(request), timeout=10)
    if resp.status_code != 200:
        return None, resp
    return resp.json(), None


def auth_view(request):
    mode = request.GET.get("mode", "login")
    error = None
    message = None

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "register":
            files = {}
            if request.FILES.get("profile_pic"):
                f = request.FILES["profile_pic"]
                files["profile_pic"] = (f.name, f.read(), f.content_type)

            data = {
                "username": request.POST.get("username", ""),
                "email": request.POST.get("email", ""),
                "password": request.POST.get("password", ""),
            }

            resp = requests.post(
                f"{AUTH_API_BASE}/register/", data=data, files=files, timeout=10
            )
            if resp.status_code == 201:
                body = resp.json()
                request.session["access_token"] = body["access"]
                request.session["refresh_token"] = body["refresh"]
                return redirect("dashboard")
            error = _format_api_error(resp)
            mode = "register"

        elif action == "login":
            resp = requests.post(
                f"{AUTH_API_BASE}/login/",
                json={
                    "username": request.POST.get("username", ""),
                    "password": request.POST.get("password", ""),
                },
                timeout=10,
            )
            if resp.status_code == 200:
                body = resp.json()
                request.session["access_token"] = body["access"]
                request.session["refresh_token"] = body["refresh"]
                return redirect("music_dashboard")
            error = _format_api_error(resp)

        elif action == "forgot_password":
            resp = requests.post(
                f"{AUTH_API_BASE}/forgot-password/",
                json={
                    "email": request.POST.get("email", ""),
                    "new_password": request.POST.get("new_password", ""),
                    "confirm_password": request.POST.get("confirm_password", ""),
                },
                timeout=10,
            )
            if resp.status_code == 200:
                message = resp.json().get("detail", "Password updated.")
                mode = "login"
            else:
                error = _format_api_error(resp)
                mode = "forgot"

    return render(request, "login.html", {"mode": mode, "error": error, "message": message})


def dashboard_view(request):
    if not request.session.get("access_token"):
        return redirect("auth")

    error = None
    message = None

    if request.method == "POST" and request.POST.get("action") == "update_profile":
        files = {}
        if request.FILES.get("profile_pic"):
            f = request.FILES["profile_pic"]
            files["profile_pic"] = (f.name, f.read(), f.content_type)
        data = {"username": request.POST.get("username", "")}
        resp = requests.patch(
            f"{AUTH_API_BASE}/profile/",
            headers=_auth_headers(request),
            data=data,
            files=files,
            timeout=10,
        )
        if resp.status_code == 200:
            message = "Profile updated."
        else:
            error = _format_api_error(resp)

    profile, err_resp = _get_profile(request)
    if err_resp is not None:
        request.session.flush()
        return redirect("auth")

    return render(
        request,
        "dashboard.html",
        {"profile": profile, "error": error, "message": message},
    )


def logout_view(request):
    request.session.flush()
    return redirect("auth")


def music_dashboard_view(request):
    if not request.session.get("access_token"):
        return redirect("auth")

    message = None
    error = None

    if request.method == "POST" and request.POST.get("action") == "update_profile":
        username = request.POST.get("username", "").strip()
        data = {"username": username} if username else {}
        files = {}
        uploaded_pic = request.FILES.get("profile_pic")
        if uploaded_pic:
            files["profile_pic"] = (
                uploaded_pic.name,
                uploaded_pic.read(),
                uploaded_pic.content_type or "application/octet-stream",
            )

        resp = requests.patch(
            f"{AUTH_API_BASE}/profile/",
            data=data,
            files=files or None,
            headers=_auth_headers(request),
            timeout=10,
        )
        if resp.status_code in (200, 202):
            request.session["profile_updated_msg"] = "Profile updated."
            return redirect("music_dashboard")
        error = _format_api_error(resp)

    profile, err_resp = _get_profile(request)
    if err_resp is not None:
        request.session.flush()
        return redirect("auth")

    if not message:
        message = request.session.pop("profile_updated_msg", None)

    q = request.GET.get("q", "").strip()
    search_data = None

    if q:
        resp = requests.get(
            f"{MUSIC_API_BASE}/search/",
            params={"q": q},
            headers=_auth_headers(request),
            timeout=10,
        )
        if resp.status_code == 200:
            search_data = resp.json()
            tracks = search_data.get("tracks", [])
        else:
            tracks = []
            error = _format_api_error(resp)
    else:
        resp = requests.get(f"{MUSIC_API_BASE}/tracks/", headers=_auth_headers(request), timeout=10)
        if resp.status_code == 200:
            tracks = _extract_list(resp)
        else:
            tracks = []
            error = _format_api_error(resp)

    artists_map = {}
    for t in tracks:
        artists = sorted(artists_map.values(), key=lambda a: a["name"])
        name = t.get("artist_name") or "Unknown Artist"
        artist_id = t.get("artist")
        image_url = t.get("artist_image_url")
        key = artist_id if artist_id is not None else name
        if key not in artists_map:
            artists_map[key] = {
                "id": artist_id,
                "name": name,
                "image_url": image_url,
                "track_count": 0,
            }
        elif not artists_map[key]["image_url"] and image_url:
            artists_map[key]["image_url"] = image_url
        artists_map[key]["track_count"] += 1

    playlists_resp = requests.get(
        f"{MUSIC_API_BASE}/playlists/", headers=_auth_headers(request), timeout=10
    )
    playlists = _extract_list(playlists_resp)

    now_playing = request.session.get("now_playing")
    if isinstance(now_playing, dict):
        audio_url = (
            now_playing.get("audio_url")
            or now_playing.get("audio_file_url")
            or now_playing.get("audio")
            or ""
        ).strip()
        if audio_url and audio_url.startswith("/"):
            audio_url = f"http://127.0.0.1:8000{audio_url}"
        now_playing = {**now_playing, "audio_url": audio_url}
        request.session["now_playing"] = now_playing

    return render(
        request,
        "dashboard.html",
        {
            "profile": profile,
            "q": q,
            "tracks": tracks,
            "artists": artists,
            "playlists": playlists,
            "search_data": search_data,
            "now_playing": now_playing,
            "should_autoplay": request.session.pop("should_autoplay", False),
            "message": message,
            "error": error,
        },
    )

def play_track_view(request, track_id):
    if not request.session.get("access_token"):
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"detail": "Unauthorized"}, status=401)
        return redirect("auth")

    if request.method == "POST":
        resp = requests.post(
            f"{MUSIC_API_BASE}/tracks/{track_id}/play/",
            headers=_auth_headers(request),
            timeout=10,
        )
        if resp.status_code == 200:
            track = resp.json()
            audio_url = (
                track.get("audio_url")
                or track.get("audio_file_url")
                or track.get("audio")
                or ""
            ).strip()
            if audio_url and audio_url.startswith("/"):
                audio_url = f"http://127.0.0.1:8000{audio_url}"
            track["audio_url"] = audio_url

            cover_url = (
                track.get("cover_url")
                or track.get("cover_image_url")
                or track.get("cover_image")
                or ""
            ).strip()
            if cover_url and cover_url.startswith("/"):
                cover_url = f"http://127.0.0.1:8000{cover_url}"
            track["cover_url"] = cover_url

            request.session["now_playing"] = track
            request.session["should_autoplay"] = True

            wants_json = (
                request.headers.get("x-requested-with") == "XMLHttpRequest"
                or "application/json" in request.headers.get("accept", "")
            )
            if wants_json:
                return JsonResponse({"track": track})

    return redirect(request.META.get("HTTP_REFERER") or "music_dashboard")

def toggle_like_view(request, track_id):
    if not request.session.get("access_token"):
        return redirect("auth")

    if request.method == "POST":
        requests.post(
            f"{MUSIC_API_BASE}/tracks/{track_id}/like/",
            headers=_auth_headers(request),
            timeout=10,
        )

    return redirect(request.META.get("HTTP_REFERER") or "music_dashboard")


def _normalize_now_playing(request):
    now_playing = request.session.get("now_playing")
    if not isinstance(now_playing, dict):
        return None

    audio_url = (
        now_playing.get("audio_url")
        or now_playing.get("audio_file_url")
        or now_playing.get("audio")
        or ""
    ).strip()
    if audio_url and audio_url.startswith("/"):
        audio_url = f"http://127.0.0.1:8000{audio_url}"

    cover_url = (
        now_playing.get("cover_url")
        or now_playing.get("cover_image_url")
        or now_playing.get("cover_image")
        or ""
    ).strip()
    if cover_url and cover_url.startswith("/"):
        cover_url = f"http://127.0.0.1:8000{cover_url}"

    normalized = {**now_playing, "audio_url": audio_url, "cover_url": cover_url}
    request.session["now_playing"] = normalized
    return normalized


def liked_songs_view(request):
    if not request.session.get("access_token"):
        return redirect("auth")

    profile, err_resp = _get_profile(request)
    if err_resp is not None:
        request.session.flush()
        return redirect("auth")

    error = None
    resp = requests.get(f"{MUSIC_API_BASE}/liked/", headers=_auth_headers(request), timeout=10)
    if resp.status_code == 200:
        liked_items = _extract_list(resp)
    else:
        liked_items = []
        error = _format_api_error(resp)

    return render(
        request,
        "liked_songs.html",
        {
            "profile": profile,
            "liked_items": liked_items,
            "now_playing": _normalize_now_playing(request),
            "should_autoplay": request.session.pop("should_autoplay", False),
            "error": error,
        },
    )


def playlists_view(request, playlist_id=None):
    if not request.session.get("access_token"):
        return redirect("auth")

    profile, err_resp = _get_profile(request)
    if err_resp is not None:
        request.session.flush()
        return redirect("auth")

    error = None
    message = None

    if request.method == "POST":
        action = request.POST.get("action")

        if action in ("create_playlist", "edit_playlist"):
            data = {
                "name": request.POST.get("name", "").strip(),
                "description": request.POST.get("description", "").strip(),
                "is_public": "true" if request.POST.get("is_public") == "on" else "false",
            }
            files = {}
            if request.FILES.get("cover_image"):
                f = request.FILES["cover_image"]
                files["cover_image"] = (f.name, f.read(), f.content_type)

            if action == "edit_playlist" and playlist_id:
                resp = requests.patch(
                    f"{MUSIC_API_BASE}/playlists/{playlist_id}/",
                    headers=_auth_headers(request),
                    data=data,
                    files=files,
                    timeout=10,
                )
                if resp.status_code == 200:
                    message = "Playlist updated."
                else:
                    error = _format_api_error(resp)
            else:
                resp = requests.post(
                    f"{MUSIC_API_BASE}/playlists/",
                    headers=_auth_headers(request),
                    data=data,
                    files=files,
                    timeout=10,
                )
                if resp.status_code == 201:
                    playlist_id = resp.json().get("id")
                    message = "Playlist created."
                    return redirect("playlist_detail", playlist_id=playlist_id)
                error = _format_api_error(resp)

        elif action == "delete_playlist" and playlist_id:
            resp = requests.delete(
                f"{MUSIC_API_BASE}/playlists/{playlist_id}/",
                headers=_auth_headers(request),
                timeout=10,
            )
            if resp.status_code in (200, 204):
                return redirect("playlists")
            error = _format_api_error(resp)

        elif action == "add_track" and playlist_id:
            track_id = request.POST.get("track_id")
            if track_id:
                resp = requests.post(
                    f"{MUSIC_API_BASE}/playlists/{playlist_id}/tracks/",
                    headers=_auth_headers(request),
                    json={"track_id": int(track_id)},
                    timeout=10,
                )
                if resp.status_code in (200, 201):
                    message = "Track added to playlist."
                else:
                    error = _format_api_error(resp)

        elif action == "remove_track" and playlist_id:
            track_id = request.POST.get("track_id")
            if track_id:
                resp = requests.delete(
                    f"{MUSIC_API_BASE}/playlists/{playlist_id}/tracks/{track_id}/",
                    headers=_auth_headers(request),
                    timeout=10,
                )
                if resp.status_code in (200, 204):
                    message = "Track removed from playlist."
                else:
                    error = _format_api_error(resp)

    playlists_resp = requests.get(
        f"{MUSIC_API_BASE}/playlists/", headers=_auth_headers(request), timeout=10
    )
    playlists = _extract_list(playlists_resp)

    tracks_resp = requests.get(
        f"{MUSIC_API_BASE}/tracks/", headers=_auth_headers(request), timeout=10
    )
    all_tracks = _extract_list(tracks_resp)

    selected_playlist = None
    target_id = playlist_id or (playlists[0]["id"] if playlists else None)
    if target_id:
        detail_resp = requests.get(
            f"{MUSIC_API_BASE}/playlists/{target_id}/",
            headers=_auth_headers(request),
            timeout=10,
        )
        if detail_resp.status_code == 200:
            selected_playlist = detail_resp.json()

    return render(
        request,
        "playlists.html",
        {
            "profile": profile,
            "playlists": playlists,
            "selected_playlist": selected_playlist,
            "all_tracks": all_tracks,
            "now_playing": _normalize_now_playing(request),
            "should_autoplay": request.session.pop("should_autoplay", False),
            "error": error,
            "message": message,
        },
    )


def all_songs_view(request):
    if not request.session.get("access_token"):
        return redirect("auth")

    profile, err_resp = _get_profile(request)
    if err_resp is not None:
        request.session.flush()
        return redirect("auth")

    q = request.GET.get("q", "").strip()
    artist_filter = request.GET.get("artist", "").strip()
    error = None

    if q:
        resp = requests.get(
            f"{MUSIC_API_BASE}/search/",
            params={"q": q},
            headers=_auth_headers(request),
            timeout=10,
        )
        if resp.status_code == 200:
            tracks = resp.json().get("tracks", [])
        else:
            tracks = []
            error = _format_api_error(resp)
    else:
        params = {"artist": artist_filter} if artist_filter else None
        resp = requests.get(
            f"{MUSIC_API_BASE}/tracks/",
            params=params,
            headers=_auth_headers(request),
            timeout=10,
        )
        if resp.status_code == 200:
            tracks = _extract_list(resp)
            if artist_filter:
                tracks = [
                    t for t in tracks
                    if str(t.get("artist", "")) == artist_filter
                    or str(t.get("artist_name", "")).lower() == artist_filter.lower()
                ]
        else:
            tracks = []
            error = _format_api_error(resp)

    artist_name = None
    if artist_filter:
        if tracks:
            artist_name = tracks[0].get("artist_name")
        if not artist_name:
            artist_resp = requests.get(
                f"{MUSIC_API_BASE}/artists/{artist_filter}/",
                headers=_auth_headers(request),
                timeout=10,
            )
            if artist_resp.status_code == 200:
                artist_name = artist_resp.json().get("name")

    playlists_resp = requests.get(
        f"{MUSIC_API_BASE}/playlists/", headers=_auth_headers(request), timeout=10
    )
    playlists = _extract_list(playlists_resp)

    now_playing = request.session.get("now_playing")
    if isinstance(now_playing, dict):
        audio_url = (
            now_playing.get("audio_url")
            or now_playing.get("audio_file_url")
            or now_playing.get("audio")
            or ""
        ).strip()
        if audio_url and audio_url.startswith("/"):
            audio_url = f"http://127.0.0.1:8000{audio_url}"
        now_playing = {**now_playing, "audio_url": audio_url}
        request.session["now_playing"] = now_playing

    return render(
        request,
        "all_songs.html",
        {
            "profile": profile,
            "q": q,
            "artist_filter": artist_filter,
            "artist_name": artist_name,
            "tracks": tracks,
            "playlists": playlists,
            "now_playing": now_playing,
            "should_autoplay": request.session.pop("should_autoplay", False),
            "error": error,
        },
    )