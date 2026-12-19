from django.urls import path
from .views import *

urlpatterns = [
    path("", auth_view, name="auth"),
    path("dashboard/", dashboard_view, name="dashboard"),
    path("logout/", logout_view, name="logout"),
]