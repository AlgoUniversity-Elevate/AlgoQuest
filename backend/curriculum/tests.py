import json
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from ai_gateway.exceptions import AiGatewayError
from cohorts.models import Cohort
from curriculum.models import Flashcard, GeneratedQuizQuestion, Lesson, Module
from enrollments.models import Enrollment
from users.models import User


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
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status='active')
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
        
    @patch('curriculum.views._generate_content_hash', return_value='matching-hash')
    @patch('curriculum.views.generate_completion')
    def test_existing_flashcards_no_ai_call(self, mock_generate, mock_hash):
        Flashcard.objects.create(
            user=self.user,
            lesson=self.lesson,
            front="Existing F",
            back="Existing B",
            order=0,
            content_hash='matching-hash',
        )

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['flashcards']), 1)
        self.assertEqual(response.data['flashcards'][0]['front'], "Existing F")
        mock_generate.assert_not_called()
        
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


class AiEndpointsRequireEnrollmentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='outsider', email='out@example.com', password='password')
        cohort = Cohort.objects.create(name="C", slug="c", price=0, original_price=0)
        module = Module.objects.create(cohort=cohort, title="M", is_published=True)
        self.lesson = Lesson.objects.create(module=module, title="L", is_published=True)
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.views.generate_completion')
    def test_unenrolled_user_gets_403_and_no_ai_call(self, mock_generate):
        for name in ('generate-flashcards', 'generate-quiz', 'evaluate-quiz'):
            res = self.client.post(reverse(name, args=[self.lesson.id]), {'answers': []}, format='json')
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, name)
        mock_generate.assert_not_called()


class QuizGenerationCachingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='quizuser',
            email='quiz@example.com',
            password='password',
        )
        self.cohort = Cohort.objects.create(
            name="Quiz Cohort",
            slug="quiz-cohort",
            price=0,
            original_price=0,
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title="Quiz Module",
            is_published=True,
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title="Quiz Lesson",
            description="This lesson covers Python basics.",
            is_published=True,
        )
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=0,
            status='active',
        )
        self.url = reverse('generate-quiz', args=[self.lesson.id])
        self.client.force_authenticate(user=self.user)

    def valid_ai_response(self):
        return json.dumps({
            "questions": [
                {
                    "question": "What is Python?",
                    "question_type": "mcq",
                    "options": ["Language", "Fruit", "Animal", "Car"],
                    "correct_answer": 0,
                    "explanation": "Python is a programming language.",
                }
            ]
        })

    @patch('curriculum.views.generate_completion')
    def test_quiz_generation_saves_questions_with_content_hash(
        self, mock_generate
    ):
        mock_generate.return_value = self.valid_ai_response()

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['questions']), 1)
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 1)

        saved_question = GeneratedQuizQuestion.objects.get()
        self.assertEqual(len(saved_question.content_hash), 64)
        mock_generate.assert_called_once()

    @patch(
        'curriculum.views._generate_content_hash',
        return_value='matching-hash',
    )
    @patch('curriculum.views.generate_completion')
    def test_existing_quiz_with_matching_hash_uses_cache(
        self, mock_generate, mock_hash
    ):
        GeneratedQuizQuestion.objects.create(
            user=self.user,
            lesson=self.lesson,
            question="Cached question?",
            question_type="mcq",
            options=["A", "B", "C", "D"],
            correct_answer=0,
            explanation="Cached explanation.",
            order=0,
            content_hash='matching-hash',
        )

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['questions']), 1)
        self.assertEqual(
            response.data['questions'][0]['question'],
            "Cached question?",
        )
        mock_generate.assert_not_called()

    @patch('curriculum.views.generate_completion')
    def test_malformed_quiz_json_returns_500(self, mock_generate):
        mock_generate.return_value = "Not valid JSON"

        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 0)

    @patch('curriculum.views.generate_completion')
    def test_quiz_gateway_error_returns_503(self, mock_generate):
        mock_generate.side_effect = AiGatewayError("API failed")

        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 0)
