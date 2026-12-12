from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from rest_framework import serializers

from .models import UserProfile

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    provider_type = serializers.SerializerMethodField()
    organization_name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "provider_type",
            "organization_name",
            "phone",
        ]

    def get_role(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.role if profile else UserProfile.Role.EMERGENCY_REQUESTER

    def get_provider_type(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.provider_type if profile else UserProfile.ProviderType.NONE

    def get_organization_name(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.organization_name if profile else ""

    def get_phone(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.phone if profile else ""


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=6)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    role = serializers.ChoiceField(
        choices=UserProfile.Role.choices,
        default=UserProfile.Role.EMERGENCY_REQUESTER,
    )
    provider_type = serializers.ChoiceField(
        choices=UserProfile.ProviderType.choices,
        default=UserProfile.ProviderType.NONE,
        required=False,
    )
    organization_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)

    def validate_username(self, value):
        cleaned = value.strip()
        if User.objects.filter(username__iexact=cleaned).exists():
            raise serializers.ValidationError("Username is already registered.")
        return cleaned

    def validate_email(self, value):
        cleaned = value.strip().lower()
        if cleaned and User.objects.filter(email__iexact=cleaned).exists():
            raise serializers.ValidationError("Email is already registered.")
        return cleaned

    def validate(self, attrs):
        role = attrs.get("role", UserProfile.Role.EMERGENCY_REQUESTER)
        provider_type = attrs.get("provider_type", UserProfile.ProviderType.NONE)
        org_name = attrs.get("organization_name", "").strip()

        if role == UserProfile.Role.EMERGENCY_PROVIDER:
            if provider_type == UserProfile.ProviderType.NONE:
                raise serializers.ValidationError(
                    {"provider_type": "Provider type is required for emergency response providers."}
                )
            if not org_name:
                raise serializers.ValidationError(
                    {"organization_name": "Organization name is required for emergency response providers."}
                )
        else:
            attrs["provider_type"] = UserProfile.ProviderType.NONE

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        role = validated_data.pop("role")
        provider_type = validated_data.pop("provider_type", UserProfile.ProviderType.NONE)
        organization_name = validated_data.pop("organization_name", "").strip()
        phone = validated_data.pop("phone", "").strip()
        password = validated_data.pop("password")

        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=password,
            first_name=validated_data.get("first_name", "").strip(),
            last_name=validated_data.get("last_name", "").strip(),
        )
        UserProfile.objects.create(
            user=user,
            role=role,
            provider_type=provider_type,
            organization_name=organization_name,
            phone=phone,
        )
        return user


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = attrs.get("identifier", "").strip()
        password = attrs.get("password", "")

        # allow login using either username or email
        username = identifier
        if "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                username = matched_user.username

        user = authenticate(username=username, password=password)
        if user is None or not user.is_active:
            raise serializers.ValidationError("Invalid credentials.")

        attrs["user"] = user
        return attrs
