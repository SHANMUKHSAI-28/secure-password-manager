from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Credential, UserProfile
from .encryption import encrypt_password, decrypt_password

class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source='profile.role', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'role')

class RegisterSerializer(serializers.ModelSerializer):
    role = serializers.CharField(write_only=True, required=False, default='USER')

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'role')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        role = validated_data.pop('role', 'USER')
        user = User.objects.create_user(
            validated_data['username'],
            validated_data['email'],
            validated_data['password']
        )
        # Profile is created by signal, just update the role
        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.role = role
        profile.save()
        return user

class CredentialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Credential
        fields = '__all__'  # Include all fields from the Credential model

    def to_representation(self, instance):
        """Decrypt password when sending to client"""
        ret = super().to_representation(instance)
        if 'password' in ret:
            ret['password'] = decrypt_password(instance.password)
        return ret

    def create(self, validated_data):
        """Encrypt password before saving"""
        if 'password' in validated_data:
            validated_data['password'] = encrypt_password(validated_data['password'])
        return super().create(validated_data)

    def update(self, instance, validated_data):
        """Encrypt password before updating"""
        if 'password' in validated_data:
            validated_data['password'] = encrypt_password(validated_data['password'])
        return super().update(instance, validated_data)

class CredentialCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Credential
        fields = ['service_name', 'username', 'password', 'url', 'notes', 'category']

class CredentialUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Credential
        fields = ['service_name', 'username', 'password', 'url', 'notes', 'category']

# We need to import AuditLog at the top or use string reference if defined in same app
from .models import AuditLog
class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    class Meta:
        model = AuditLog
        fields = '__all__'