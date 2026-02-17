from rest_framework import viewsets, generics, permissions
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from .models import Credential, AuditLog
from .serializers import CredentialSerializer, RegisterSerializer, UserSerializer, AuditLogSerializer

from django.contrib.auth.hashers import make_password, check_password

class PinView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Verify or Set PIN"""
        action = request.data.get('action') # 'set' or 'verify'
        pin = request.data.get('pin')

        if not pin:
            return Response({"error": "PIN is required"}, status=status.HTTP_400_BAD_REQUEST)

        profile = request.user.profile

        if action == 'set':
            # Hash the PIN before saving
            profile.security_pin = make_password(pin)
            profile.save()
            return Response({"message": "PIN set successfully"})

        elif action == 'verify':
            if not profile.security_pin:
                return Response({"error": "PIN not set"}, status=status.HTTP_400_BAD_REQUEST)
            
            if check_password(pin, profile.security_pin):
                return Response({"message": "PIN verified"})
            else:
                return Response({"error": "Invalid PIN"}, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({"error": "Invalid action"}, status=status.HTTP_400_BAD_REQUEST)

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        
        if not email or not password:
             return Response({"error": "Email and password are required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Find user by email
            user_obj = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"error": "User with this email does not exist"}, status=status.HTTP_400_BAD_REQUEST)
            
        # Authenticate using the found username
        user = authenticate(username=user_obj.username, password=password)

        if user:
            # Get or create token
            token, created = Token.objects.get_or_create(user=user)
            
            # Log the login action
            AuditLog.objects.create(
                user=user,
                action='LOGIN',
                resource='System',
                details='User logged in successfully',
                ip_address=request.META.get('REMOTE_ADDR')
            )
            return Response({
                "message": "Login successful", 
                "token": token.key,
                "user": UserSerializer(user).data
            })
        
        return Response({"error": "Incorrect password"}, status=status.HTTP_400_BAD_REQUEST)

class CredentialViewSet(viewsets.ModelViewSet):
    serializer_class = CredentialSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Critical Security Fix: Only return credentials belonging to the current user
        return Credential.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # Automatically assign the current user
        instance = serializer.save(user=self.request.user)
        self._log_action('CREATE', instance)

    def perform_update(self, serializer):
        instance = serializer.save()
        self._log_action('UPDATE', instance)

    def perform_destroy(self, instance):
        self._log_action('DELETE', instance)
        instance.delete()

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        self._log_action('READ', instance)
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def _log_action(self, action, instance):
        AuditLog.objects.create(
            user=self.request.user,
            action=action,
            resource=f"Credential: {instance.service_name}",
            details=f"Action performed on {instance.service_name} ({instance.username})",
            ip_address=self.request.META.get('REMOTE_ADDR')
        )

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Admin-only view to see all audit logs.
    """
    queryset = AuditLog.objects.all().order_by('-timestamp')
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAdminUser]