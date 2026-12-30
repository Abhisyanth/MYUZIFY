import io
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


def make_test_image(filename="avatar.png"):
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), color=(30, 144, 255)).save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(filename, buf.read(), content_type="image/png")


def extract_tokens(data):
    """Support both top-level {'access','refresh'} and nested {'tokens': {...}}."""
    if not isinstance(data, dict):
        return None, None
    container = data.get("tokens") if isinstance(data.get("tokens"), dict) else data
    return container.get("access"), container.get("refresh")


class AccountsAPITestCase(APITestCase):
    def setUp(self):
        self.register_url = "/api/auth/register/"
        self.login_url = "/api/auth/login/"
        self.profile_url = "/api/auth/profile/"
        self.refresh_url = "/api/auth/refresh/"
        self.forgot_password_url = "/api/auth/forgot-password/"

        self.username = "abhi1701"
        self.email = "abhi@gmail.com"
        self.password = "Abhi@1701"

        self.user = User.objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password,
        )

    def _post_flexible(self, url, payloads, formats=("multipart", "json")):
        last_res = None
        for payload in payloads:
            for fmt in formats:
                res = self.client.post(url, payload, format=fmt)
                last_res = res
                if res.status_code in (status.HTTP_200_OK, status.HTTP_201_CREATED):
                    return res
        return last_res

    def _login(self, password=None):
        pwd = password if password is not None else self.password
        payloads = [
            {"email": self.email, "password": pwd},
            {"username": self.username, "password": pwd},
            {"login": self.email, "password": pwd},
        ]
        return self._post_flexible(self.login_url, payloads)

    def test_register_requires_fields(self):
        res = self.client.post(self.register_url, {}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_success_with_multipart(self):
        payload = {
            "username": "abhi_new",
            "email": "abhi_new@gmail.com",
            "password": "StrongPass@123",
            "profile_pic": make_test_image("new_avatar.png"),
        }
        res = self.client.post(self.register_url, payload, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        self.assertTrue(User.objects.filter(email="abhi_new@gmail.com").exists())

    def test_login_wrong_password_rejected(self):
        res = self._login(password="WrongPass@999")
        self.assertIn(
            res.status_code,
            (status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED),
            res.data,
        )

    def test_login_success_and_token_flow(self):
        res = self._login()
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.data)

        access, refresh = extract_tokens(res.data)
        self.assertIsNotNone(access, f"Missing access token in: {res.data}")
        self.assertIsNotNone(refresh, f"Missing refresh token in: {res.data}")

        # Profile unauthenticated check
        unauth = self.client.get(self.profile_url)
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        # Profile authenticated GET
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        prof = self.client.get(self.profile_url)
        self.assertEqual(prof.status_code, status.HTTP_200_OK, prof.data)

        # Profile PATCH
        patch_res = self.client.patch(
            self.profile_url,
            {"username": "abhi_updated", "profile_pic": make_test_image("upd.png")},
            format="multipart",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK, patch_res.data)

        # Refresh token
        self.client.credentials()
        ref_res = self.client.post(self.refresh_url, {"refresh": refresh}, format="json")
        self.assertEqual(ref_res.status_code, status.HTTP_200_OK, ref_res.data)
        new_access, _ = extract_tokens(ref_res.data)
        self.assertIsNotNone(new_access, f"Missing new access token in: {ref_res.data}")

    def test_forgot_password_reset(self):
        new_pwd = "NewPassword@456"
        payloads = [
            {"email": self.email, "password": new_pwd},
            {"email": self.email, "new_password": new_pwd, "confirm_password": new_pwd},
            {"email": self.email, "new_password": new_pwd},
        ]
        res = self._post_flexible(self.forgot_password_url, payloads)
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.data)

        old_login = self._login(password=self.password)
        self.assertIn(
            old_login.status_code,
            (status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED),
            old_login.data,
        )

        new_login = self._login(password=new_pwd)
        self.assertEqual(new_login.status_code, status.HTTP_200_OK, new_login.data)