from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from main_menu.models import Camera, Group
from rest_framework import status
import unittest

class CameraModelTest(TestCase):
    def setUp(self):
        self.group = Group.objects.create(group_name="Test Group")
        self.camera = Camera.objects.create(
            url="http://192.168.1.100/stream",
            camera_username="admin",
            camera_password="password123",
            camera_number=1,
            camera_name="Test Camera",
            group_name=self.group
        )

    def test_camera_creation(self):
        """Test if the camera object is created correctly."""
        self.assertEqual(self.camera.url, "http://192.168.1.100/stream")
        self.assertEqual(self.camera.camera_name, "Test Camera")
        self.assertEqual(str(self.camera), "Test Camera / #1")

class CameraAPITest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_superuser(username='admin', email='admin@test.com', password='password')
        self.client.force_login(self.user)
        self.group = Group.objects.create(group_name="Test Group API")

    def test_get_cameras(self):
        """Test retrieving the list of cameras."""
        Camera.objects.create(
            url="http://192.168.1.101/stream",
            camera_number=2,
            camera_name="API Test Camera",
            group_name=self.group
        )
        response = self.client.get(reverse('main_menu:cameras'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

class BasicLogicTest(unittest.TestCase):
    def test_math(self):
        self.assertEqual(1 + 1, 2)
