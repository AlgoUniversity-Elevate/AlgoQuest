import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from curriculum.models import Module, Lesson, Flashcard, GeneratedQuizQuestion
from curriculum.ai_schemas import FlashcardsResponse
from curriculum.views import _validate_llm_output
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
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status='active')
        self.url = reverse('generate-flashcards', args=[self.lesson.id])
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_valid_generation(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(
            text=json.dumps({
               "flashcards": [
                {"front": "F1", "back": "B1"},
                {"front": "F2", "back": "B2"},
                {"front": "F3", "back": "B3"},
                {"front": "F4", "back": "B4"},
                {"front": "F5", "back": "B5"}
            ]
        }),
         provider="test",
         model="test-model"
    )
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Flashcard.objects.count(), 5)
        self.assertEqual(len(response.data['flashcards']), 5)
        
    @patch('curriculum.views.generate_completion_with_metadata')
    def test_existing_flashcards_no_ai_call(self, mock_generate):
        Flashcard.objects.create(user=self.user, lesson=self.lesson, front="Existing F", back="Existing B", order=0)
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['flashcards']), 1)
        self.assertEqual(response.data['flashcards'][0]['front'], "Existing F")
        mock_generate.assert_not_called()

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_malformed_json(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(text="This is not valid JSON", provider="test", model="test-model")
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_invalid_card_count(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(
             text=json.dumps({
                  "flashcards": [
                      {"front": "F1", "back": "B1"}
                ]
            }),
            provider="test",
            model="test-model"
        )

        response = self.client.post(self.url)
        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR
       )
    @patch('curriculum.views.generate_completion_with_metadata')
    def test_empty_fields(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(text=json.dumps({
            "flashcards": [
                {"front": "F1", "back": "B1"},
                {"front": "F2", "back": "B2"},
                {"front": "F3", "back": "B3"},
                {"front": "F4", "back": "B4"},
                {"front": "", "back": "B5"}
            ]
        }), provider="test", model="test-model")
        
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(Flashcard.objects.count(), 0)

    @patch('curriculum.views.generate_completion_with_metadata')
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

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_unenrolled_user_gets_403_and_no_ai_call(self, mock_generate):
        for name in ('generate-flashcards', 'generate-quiz', 'evaluate-quiz'):
            res = self.client.post(reverse(name, args=[self.lesson.id]), {'answers': []}, format='json')
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, name)
        mock_generate.assert_not_called()
class LLMOutputValidationTests(TestCase):

    def setUp(self):
        self.valid_reply = json.dumps({
            "flashcards": [
                {"front": f"Front {i}", "back": f"Back {i}"}
                for i in range(5)
            ]
        })

    @patch("curriculum.views.generate_completion_with_metadata")
    def test_valid_output_does_not_need_repair(self, mock_generate):
        result = _validate_llm_output(
            self.valid_reply,
            FlashcardsResponse,
            "flashcards",
        )

        self.assertEqual(len(result["flashcards"]), 5)
        mock_generate.assert_not_called()

    @patch("curriculum.views.generate_completion_with_metadata")
    def test_invalid_output_is_repaired(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(text=self.valid_reply, provider="test", model="test-model")

        result = _validate_llm_output(
            "Invalid JSON",
            FlashcardsResponse,
            "flashcards",
        )

        self.assertEqual(len(result["flashcards"]), 5)
        mock_generate.assert_called_once()

    @patch("curriculum.views.generate_completion_with_metadata")
    def test_invalid_output_after_repair_is_rejected(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(text=json.dumps({
            "flashcards": [
                {"front": "Front 1", "back": "Back 1"}
            ]
        }), provider="test", model="test-model")

        with self.assertRaises(ValueError):
            _validate_llm_output(
                "Invalid JSON",
                FlashcardsResponse,
                "flashcards",
            )

        mock_generate.assert_called_once()

    @patch("curriculum.views.generate_completion_with_metadata")
    def test_repair_provider_error_is_raised(self, mock_generate):
        mock_generate.side_effect = AiGatewayError("API failed")

        with self.assertRaises(AiGatewayError):
            _validate_llm_output(
                "Invalid JSON",
                FlashcardsResponse,
                "flashcards",
            )

        mock_generate.assert_called_once()
class QuizGenerationAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='quizuser',
            email='quiz@example.com',
            password='password'
        )
        self.cohort = Cohort.objects.create(
            name="Quiz Cohort",
            slug="quiz-cohort",
            price=0,
            original_price=0
        )
        self.module = Module.objects.create(
            cohort=self.cohort,
            title="Quiz Module",
            is_published=True
        )
        self.lesson = Lesson.objects.create(
            module=self.module,
            title="Quiz Lesson",
            description="Python programming basics",
            is_published=True
        )
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=0,
            status='active'
        )
        self.url = reverse('generate-quiz', args=[self.lesson.id])
        self.client.force_authenticate(user=self.user)

    def valid_quiz(self):
        return {
            "questions": [
                {
                    "question": f"Question {i}",
                    "question_type": "mcq",
                    "options": ["A", "B", "C", "D"],
                    "correct_answer": 0,
                    "explanation": "Option A is correct."
                }
                for i in range(10)
            ]
        }

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_valid_quiz_generation(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(text=json.dumps(self.valid_quiz()), provider="test", model="test-model")

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 10)
        self.assertEqual(len(response.data['questions']), 10)

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_invalid_quiz_answer_index(self, mock_generate):
        quiz = self.valid_quiz()
        quiz["questions"][0]["correct_answer"] = 5
        mock_generate.return_value = SimpleNamespace(text=json.dumps(quiz), provider="test", model="test-model")

        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        )
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 0)

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_invalid_quiz_option_count(self, mock_generate):
        quiz = self.valid_quiz()
        quiz["questions"][0]["options"] = ["A", "B"]
        mock_generate.return_value = SimpleNamespace(text=json.dumps(quiz), provider="test", model="test-model")

        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        )
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 0)

    @patch('curriculum.views.generate_completion_with_metadata')
    def test_invalid_quiz_is_repaired(self, mock_generate):
        quiz = self.valid_quiz()
        invalid_quiz = json.dumps({
            "questions": [{"question": "Invalid"}]
        })

        mock_generate.side_effect = [
            SimpleNamespace(text=invalid_quiz, provider="test", model="test-model"),
            SimpleNamespace(text=json.dumps(quiz), provider="test", model="test-model"),
        ]

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(GeneratedQuizQuestion.objects.count(), 10)
        self.assertEqual(mock_generate.call_count, 2)
