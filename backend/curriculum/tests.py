import json
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from curriculum.models import Module, Lesson, Flashcard
from users.models import User
from ai_gateway.exceptions import AiGatewayError

class FlashcardsAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', email='test@example.com', password='password')
        self.cohort = Cohort.objects.create(name="Test Cohort", slug="test-cohort", price=0, original_price=0)
        self.module = Module.objects.create(cohort=self.cohort, title="Test Module", is_published=True)
        self.lesson = Lesson.objects.create(
            module=self.module, 
            title="Test Lesson", 
            description="Test Description",
            is_published=True
        )
        self.url = reverse('generate-flashcards', args=[self.lesson.id])
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.views.generate_completion')
    def test_valid_generation(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"},
                {"front": "F2", "back": "B2"},
                {"front": "F3", "back": "B3"},
                {"front": "F4", "back": "B4"},
                {"front": "F5", "back": "B5"}
            ]
        })
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Flashcard.objects.count(), 5)
        self.assertEqual(len(response.data['flashcards']), 5)
        
    @patch('curriculum.views.generate_completion')
    def test_existing_flashcards_no_ai_call(self, mock_generate):
        Flashcard.objects.create(lesson=self.lesson, front="Existing F", back="Existing B", order=0)
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['flashcards']), 1)
        self.assertEqual(response.data['flashcards'][0]['front'], "Existing F")
        mock_generate.assert_not_called()

    @patch('curriculum.views.generate_completion')
    def test_malformed_json(self, mock_generate):
        mock_generate.return_value = "This is not valid JSON"
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_invalid_card_count(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"}
            ]
        })
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_empty_fields(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"},
                {"front": "F2", "back": "B2"},
                {"front": "F3", "back": "B3"},
                {"front": "F4", "back": "B4"},
                {"front": "", "back": "B5"}
            ]
        })
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_aigateway_error(self, mock_generate):
        mock_generate.side_effect = AiGatewayError("API failed")
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(Flashcard.objects.count(), 0)
