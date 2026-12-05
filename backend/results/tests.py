from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Result


class ResultApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("teacher", password="pass")
        self.token = Token.objects.create(user=self.user)

    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["database"], "ok")
        self.assertEqual(response.data["redis"], "ok")

    def test_lookup_uses_cache(self):
        Result.objects.create(
            student_id="STU001",
            student_name="Alice",
            subject="Mathematics",
            marks=92,
            grade="A+",
        )
        first = self.client.get("/api/results/STU001/")
        second = self.client.get("/api/results/STU001/")
        self.assertEqual(first.data["source"], "database")
        self.assertEqual(second.data["source"], "cache")

    def test_lookup_missing_student(self):
        response = self.client.get("/api/results/NOPE/")
        self.assertEqual(response.status_code, 404)

    def test_upload_requires_authentication(self):
        response = self.client.post("/api/results/upload/")
        self.assertEqual(response.status_code, 401)

    def test_upload_csv(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        payload = b"student_id,student_name,subject,marks,grade\nSTU002,Bob,Physics,80,B\n"
        upload = SimpleUploadedFile("results.csv", payload, content_type="text/csv")
        response = self.client.post(
            "/api/results/upload/", {"file": upload}, format="multipart"
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Result.objects.filter(student_id="STU002").exists())
