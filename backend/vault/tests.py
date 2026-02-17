from django.test import TestCase
from .models import Credential

class CredentialModelTest(TestCase):
    def setUp(self):
        Credential.objects.create(
            username='testuser',
            password='securepassword123',
            service_name='Test Service'
        )

    def test_credential_creation(self):
        credential = Credential.objects.get(username='testuser')
        self.assertEqual(credential.service_name, 'Test Service')
        self.assertEqual(credential.username, 'testuser')
        self.assertNotEqual(credential.password, 'securepassword123')  # Assuming password is encrypted

    def test_credential_str(self):
        credential = Credential.objects.get(username='testuser')
        self.assertEqual(str(credential), 'Test Service - testuser')  # Adjust based on __str__ method in models

    def test_credential_update(self):
        credential = Credential.objects.get(username='testuser')
        credential.password = 'newsecurepassword456'
        credential.save()
        updated_credential = Credential.objects.get(username='testuser')
        self.assertEqual(updated_credential.password, 'newsecurepassword456')

    def test_credential_deletion(self):
        credential = Credential.objects.get(username='testuser')
        credential.delete()
        with self.assertRaises(Credential.DoesNotExist):
            Credential.objects.get(username='testuser')