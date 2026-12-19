from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "profile_pic"]

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            profile_pic=validated_data.get("profile_pic"),
        )


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "profile_pic"]
        read_only_fields = ["id", "email"]

class ForgotPasswordDirectSerializer(serializers.Serializer):
    email = serializers.EmailField()
    new_password = serializers.CharField(write_only = True, validators = [validate_password])
    confirm_password = serializers.CharField(write_only = True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords don't match!"})
        return attrs