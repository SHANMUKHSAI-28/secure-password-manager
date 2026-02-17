from django.contrib import admin
from .models import Credential, UserProfile, AuditLog

admin.site.register(Credential)
admin.site.register(UserProfile)
admin.site.register(AuditLog)