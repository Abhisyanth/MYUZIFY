from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class MusicAPISmokeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="abhi1701",
            password="test-password-123",
        )
        self.artists_url = "/api/music/artists/"
        self.playlists_url = "/api/music/playlists/"

    def test_artists_requires_auth(self):
        res = self.client.get(self.artists_url)
        self.assertIn(res.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_authenticated_artists_and_playlist_flow(self):
        login_res = self.client.post(
            "/api/auth/login/",
            {"username": "abhi1701", "password": "test-password-123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        token = login_res.data["access"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        artists_res = self.client.get(self.artists_url)
        self.assertEqual(artists_res.status_code, status.HTTP_200_OK)

        create_res = self.client.post(
            self.playlists_url,
            {"name": "Smoke Test Playlist"},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)

        playlist_id = create_res.data["id"]
        delete_res = self.client.delete(f"{self.playlists_url}{playlist_id}/")
        self.assertIn(delete_res.status_code, (status.HTTP_200_OK, status.HTTP_204_NO_CONTENT))
