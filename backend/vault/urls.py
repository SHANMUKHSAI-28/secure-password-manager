from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CredentialViewSet, RegisterView, LoginView, AuditLogViewSet, PinView

router = DefaultRouter()
router.register(r'credentials', CredentialViewSet, basename='credential')
router.register(r'audit-logs', AuditLogViewSet, basename='auditlog')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/signup/', RegisterView.as_view(), name='auth_register'),
    path('auth/login/', LoginView.as_view(), name='auth_login'),
    path('auth/pin/', PinView.as_view(), name='auth_pin'),
]