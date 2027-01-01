import json
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from curriculum.models import (
    Module,
    Lesson,
    Flashcard,
    GeneratedQuizQuestion,
    GeneratedQuizAttempt,
)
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
        Flashcard.objects.create(user=self.user, lesson=self.lesson, front="Existing F", back="Existing B", order=0)
        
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

    @patch('curriculum.views.generate_completion')
    def test_flashcards_are_scoped_to_authenticated_user(self, mock_generate):
        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='password',
        )
        Flashcard.objects.create(
            user=other_user,
            lesson=self.lesson,
            front="Other F",
            back="Other B",
            order=0,
        )
        mock_generate.return_value = json.dumps({
            "flashcards": [
                {"front": "Own F1", "back": "Own B1"},
                {"front": "Own F2", "back": "Own B2"},
                {"front": "Own F3", "back": "Own B3"},
                {"front": "Own F4", "back": "Own B4"},
                {"front": "Own F5", "back": "Own B5"},
            ]
        })

        response = self.client.post(reverse('generate-flashcards', args=[self.lesson.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [card['front'] for card in response.data['flashcards']],
            ['Own F1', 'Own F2', 'Own F3', 'Own F4', 'Own F5'],
        )


class AiQuizAPITests(APITestCase):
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
            description="Definitions and examples",
            is_published=True,
        )
        Enrollment.objects.create(
            user=self.user,
            cohort=self.cohort,
            amount=0,
            status='active',
        )
        self.client.force_authenticate(user=self.user)

    @patch('curriculum.views.generate_completion')
    def test_generate_exactly_ten_quiz_questions(self, mock_generate):
        questions = [
            {
                "question": f"Question {index}",
                "question_type": "mcq",
                "options": ["A", "B", "C", "D"],
                "correct_answer": index % 4,
                "explanation": f"Explanation {index}",
            }
            for index in range(10)
        ]
        mock_generate.return_value = json.dumps({"questions": questions})

        response = self.client.post(
            reverse('generate-quiz', args=[self.lesson.id]),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['questions']), 10)
        self.assertEqual(GeneratedQuizQuestion.objects.filter(
            user=self.user,
            lesson=self.lesson,
        ).count(), 10)

    @patch('curriculum.views.generate_completion')
    def test_existing_quiz_is_reused_without_ai_call(self, mock_generate):
        GeneratedQuizQuestion.objects.create(
            user=self.user,
            lesson=self.lesson,
            question="Existing question",
            question_type="true_false",
            options=["True", "False"],
            correct_answer=0,
            explanation="Existing explanation",
            order=0,
        )

        response = self.client.post(
            reverse('generate-quiz', args=[self.lesson.id]),
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['questions']), 1)
        mock_generate.assert_not_called()

    def test_evaluate_quiz_scores_answers_and_saves_attempt(self):
        question = GeneratedQuizQuestion.objects.create(
            user=self.user,
            lesson=self.lesson,
            question="Which is correct?",
            question_type="mcq",
            options=["A", "B", "C", "D"],
            correct_answer=2,
            explanation="C is correct",
            order=0,
        )

        response = self.client.post(
            reverse('evaluate-quiz', args=[self.lesson.id]),
            {'answers': [{'question_id': question.id, 'selected_index': 2}]},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['score'], 1)
        self.assertEqual(response.data['percentage'], 100)
        self.assertTrue(response.data['results'][0]['is_correct'])
        self.assertTrue(GeneratedQuizAttempt.objects.filter(
            user=self.user,
            lesson=self.lesson,
        ).exists())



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
