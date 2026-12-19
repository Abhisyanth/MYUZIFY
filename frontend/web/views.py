from django.shortcuts import render, redirect
import requests

API_BASE = "http://127.0.0.1:8000/api/auth"

# Create your views here.
def _auth_headers(request):
    token = request.session.get("access_token")
    return {"Authorization":f"Bearer {token}"} if token else {}

def auth_view(request):
    mode = request.GET.get("mode", "login")
    error = None
    message = None

    if request.method == 'POST':
        action = request.POST.get("action")

        if action == "register":
            files = {}
            if request.FILES.get("profile_pic"):
                f = request.FILES["profile_pic"]
                files["profile_pic"] = (f.name, f.read(), f.content_type)

                data = {
                    "username": request.POST.get("username", ""),
                    "email": request.POST.get("email", ""),
                    "password": request.POST.get("password", "")
                }

                resp = requests.post(f"{API_BASE}/register/", data=data, files=files, timeout=10)
                if resp.status_code == 201:
                    body = resp.json()
                    request.session["access_token"] = body["access"]
                    request.session["refresh_token"] = body["refresh"]
                    return redirect("dashboard")
                error = _format_api_error(resp)
                mode = "register"

        elif action == "login":
            resp = requests.post(
                f"{API_BASE}/login/",
                json = {
                    "username" : request.POST.get("username", ""),
                    "password" : request.POST.get("password", "")
                },
                timeout=10
            )

            if resp.status_code == 200:
                body = resp.json()
                request.session["access_token"] = body["access"]
                request.session["refresh_token"] = body["refresh"]
                return redirect("dashboard")
            error = _format_api_error(resp)

        elif action == "forgot_password":
            # Direct single-interface password replacement (no separate reset page).
            resp = requests.post(
                f"{API_BASE}/forgot-password/",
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
            f"{API_BASE}/profile/",
            headers=_auth_headers(request),
            data=data,
            files=files,
            timeout=10,
        )
        if resp.status_code == 200:
            message = "Profile updated."
        else:
            error = resp.text

    profile_resp = requests.get(f"{API_BASE}/profile/", headers=_auth_headers(request), timeout=10)

    if profile_resp.status_code != 200:
        request.session.flush()
        return redirect("auth")

    profile = profile_resp.json()
    return render(
        request,
        "dashboard.html",
        {"profile": profile, "error": error, "message": message},
    )

def logout_view(request):
    request.session.flush()
    return redirect("auth")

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