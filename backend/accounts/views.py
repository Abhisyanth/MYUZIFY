from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    ForgotPasswordDirectSerializer,
    ProfileSerializer,
    RegisterSerializer
)

User = get_user_model()

class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request):
        serializer = self.get_serializer(data = request.data)
        serializer.is_valid(raise_exception = True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "user" : ProfileSerializer(user, context = {"request" : request}).data,
                "access" : str(refresh.access_token),
                "refresh" : str(refresh)
            },
            status = status.HTTP_201_CREATED
        )

class ForgotPasswordDirectView(APIView):

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ForgotPasswordDirectSerializer(data= request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact = email).first()

        if not user:
            return Response(
                {"detail": "No account found with that email"},
                status = status.HTTP_404_NOT_FOUND

            )
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Password updated. You can log in now."}, status=status.HTTP_200_OK)

class ProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_object(self):
        return self.request.user