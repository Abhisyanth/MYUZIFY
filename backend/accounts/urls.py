from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import *

urlpatterns = [
    path("register/", RegisterView.as_view(), name="api-register"),
    path("login/", TokenObtainPairView.as_view(), name="api-login"),
    path("refresh/", TokenRefreshView.as_view(), name="api-refresh"),
    path("forgot-password/", ForgotPasswordDirectView.as_view(), name="api-forgot-password"),
    path("profile/", ProfileView.as_view(), name="api-profile"),
]