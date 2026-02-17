from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from vault.models import UserProfile

class Command(BaseCommand):
    help = 'Creates a default admin user'

    def handle(self, *args, **options):
        email = 'admin@gmail.com'
        password = 'admin@123'
        username = 'admin'

        if not User.objects.filter(email=email).exists():
            user = User.objects.create_user(username=username, email=email, password=password)
            # Ensure profile exists and set role
            if not hasattr(user, 'profile'):
                UserProfile.objects.create(user=user, role='ADMIN')
            else:
                user.profile.role = 'ADMIN'
                user.profile.save()
            
            self.stdout.write(self.style.SUCCESS(f'Successfully created admin user: {email}'))
        else:
            self.stdout.write(self.style.WARNING(f'Admin user {email} already exists'))