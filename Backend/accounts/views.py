from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .serializers import LoginSerializer, RegisterSerializer, UserSummarySerializer


@api_view(["POST"])
@permission_classes([AllowAny])
def register_user(request):
    """Create a requester or emergency provider account and return an auth token."""
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"message": "Invalid registration data", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = serializer.save()
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {
            "message": "Account created successfully",
            "token": token.key,
            "user": UserSummarySerializer(user).data,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_user(request):
    """Authenticate an existing user and return an auth token."""
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"message": "Login failed", "errors": serializer.errors},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user = serializer.validated_data["user"]
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {
            "message": "Logged in successfully",
            "token": token.key,
            "user": UserSummarySerializer(user).data,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """Invalidate the active authentication token for the current user."""
    Token.objects.filter(user=request.user).delete()
    return Response({"message": "Logged out successfully"}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user(request):
    """Return the authenticated user's profile and assigned role."""
    return Response(
        {
            "message": "User profile retrieved successfully",
            "user": UserSummarySerializer(request.user).data,
        },
        status=status.HTTP_200_OK,
    )
