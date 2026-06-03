from django.contrib.auth.password_validation import validate_password
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.core.models import record_audit
from .serializers import LoginSerializer, UserSerializer, ChangePasswordSerializer


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            from django.contrib.auth import get_user_model
            user = get_user_model().objects.filter(username=request.data.get("username")).first()
            record_audit(actor=user, action="login", target="auth/login", request=request)
        return response


class LogoutView(APIView):
    """Stateless JWT logout is client-side; endpoint exists for audit symmetry."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        record_audit(actor=request.user, action="login", target="auth/logout", request=request)
        return Response({"detail": "Logged out."})


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        new_password = serializer.validated_data["new_password"]
        validate_password(new_password, request.user)
        request.user.set_password(new_password)
        request.user.save(update_fields=["password"])
        record_audit(actor=request.user, action="update", target="auth/password", request=request)
        return Response({"detail": "Password updated."}, status=status.HTTP_200_OK)
