import json
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from curriculum.models import Module, Lesson, Video, Flashcard
from users.models import User
from ai_gateway.exceptions import AiGatewayError, NoKeysConfiguredError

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

class LessonAssistantAPITests(APITestCase):                                                                                                                   
    def setUp(self):                                                                                                                                          
        self.user = User.objects.create_user(                                                                                                                 
            username='assistantuser', email='assistant@example.com', password='password'                                                                      
        )                                                                                                                                                     
        self.outsider = User.objects.create_user(                                                                                                             
            username='outsider2', email='outsider2@example.com', password='password'                                                                          
        )                                                                                                                                                     
        self.cohort = Cohort.objects.create(                                                                                                                  
            name="Assistant Cohort", slug="assistant-cohort", price=0, original_price=0                                                                       
        )                                                                                                                                                     
        self.module = Module.objects.create(                                                                                                                  
            cohort=self.cohort, title="System Design", is_published=True                                                                                      
        )                                                                                                                                                     
        self.lesson = Lesson.objects.create(                                                                                                                  
            module=self.module,                                                                                                                               
            title="Consistent Hashing",                                                                                                                       
            description="Learn how consistent hashing distributes keys across a ring of nodes.",                                                              
            is_published=True,                                                                                                                                
        )                                                                                                                                                     
        Video.objects.create(                                                                                                                                 
            lesson=self.lesson,                                                                                                                               
            title="Consistent Hashing Video",                                                                                                                 
            content_notes="- Hash ring: maps servers and keys onto a circular space.\n- Virtual nodes: reduce load skew across servers.",                     
            transcript="Consistent hashing places both servers and keys on a hash ring so adding a node only remaps a small fraction of keys.",               
        )                                                                                                                                                     
        Enrollment.objects.create(user=self.user, cohort=self.cohort, amount=0, status='active')                                                              
        self.suggestions_url = reverse('lesson-assistant-suggestions', args=[self.lesson.id])                                                                 
        self.ask_url = reverse('lesson-assistant-ask', args=[self.lesson.id])                                                                                 
        self.client.force_authenticate(user=self.user)                                                                                                        
                                                                                                                                                                
    def test_suggestions_return_starter_questions(self):                                                                                                      
        response = self.client.get(self.suggestions_url)                                                                                                      
        self.assertEqual(response.status_code, status.HTTP_200_OK)                                                                                            
        self.assertTrue(response.data['hasContext'])                                                                                                          
        self.assertGreaterEqual(len(response.data['suggestedQuestions']), 3)                                                                                  
                                                                                                                                                                
    @patch('curriculum.views.generate_completion')                                                                                                            
    def test_unenrolled_user_gets_403(self, mock_generate):                                                                                                   
        self.client.force_authenticate(user=self.outsider)                                                                                                    
        res_get = self.client.get(self.suggestions_url)                                                                                                       
        res_post = self.client.post(self.ask_url, {'question': 'What is a hash ring?'}, format='json')                                                        
        self.assertEqual(res_get.status_code, status.HTTP_403_FORBIDDEN)                                                                                      
        self.assertEqual(res_post.status_code, status.HTTP_403_FORBIDDEN)                                                                                     
        mock_generate.assert_not_called()                                                                                                                     
                                                                                                                                                                
    def test_empty_question_returns_400(self):                                                                                                                
        response = self.client.post(self.ask_url, {'question': '   '}, format='json')                                                                         
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)                                                                                   
                                                                                                                                                                
    def test_lesson_without_content_returns_422(self):                                                                                                        
        empty_lesson = Lesson.objects.create(                                                                                                                 
            module=self.module, title="Empty Lesson", order=2, is_published=True                                                                              
        )                                                                                                                                                     
        url = reverse('lesson-assistant-ask', args=[empty_lesson.id])                                                                                         
        response = self.client.post(url, {'question': 'Explain this'}, format='json')                                                                         
        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)                                                                          
                                                                                                                                                                
    @patch('curriculum.views.generate_completion')                                                                                                            
    def test_ask_returns_grounded_llm_answer_and_followups(self, mock_generate):                                                                              
        mock_generate.return_value = json.dumps({                                                                                                             
            "answer": "Virtual nodes distribute keys more evenly around the hash ring.",                                                                      
            "followUpPrompts": [                                                                                                                              
                "How are keys mapped on the hash ring?",                                                                                                      
                "What happens when a new server joins?",                                                                                                      
            ],                                                                                                                                                
        })                                                                                                                                                    
                                                                                                                                                                
        response = self.client.post(                                                                                                                          
            self.ask_url,                                                                                                                                     
            {                                                                                                                                                 
                'question': 'Why do we use virtual nodes?',                                                                                                   
                'history': [{'role': 'user', 'content': 'Hi'}, {'role': 'assistant', 'content': 'Hello!'}],                                                   
            },                                                                                                                                                
            format='json',                                                                                                                                    
        )                                                                                                                                                     
        self.assertEqual(response.status_code, status.HTTP_200_OK)                                                                                            
        self.assertEqual(response.data['mode'], 'llm')                                                                                                        
        self.assertIn('Virtual nodes', response.data['answer'])                                                                                               
        self.assertEqual(len(response.data['followUpPrompts']), 2)                                                                                            
                                                                                                                                                                
        # Verify lesson notes & transcript were included in the system prompt                                                                                 
        sent_messages = mock_generate.call_args[0][0]                                                                                                         
        self.assertEqual(sent_messages[0]['role'], 'system')                                                                                                  
        self.assertIn('ONLY', sent_messages[0]['content'])                                                                                                    
        self.assertIn('Virtual nodes', sent_messages[0]['content'])                                                                                           
        self.assertIn('hash ring', sent_messages[0]['content'])                                                                                               
                                                                                                                                                                
    @patch('curriculum.views.generate_completion')                                                                                                            
    def test_no_keys_configured_uses_extractive_fallback(self, mock_generate):                                                                                
        mock_generate.side_effect = NoKeysConfiguredError("No keys configured")                                                                               
                                                                                                                                                                
        response = self.client.post(                                                                                                                          
            self.ask_url,                                                                                                                                     
            {'question': 'What do virtual nodes do on the hash ring?'},                                                                                       
            format='json',                                                                                                                                    
        )                                                                                                                                                     
        self.assertEqual(response.status_code, status.HTTP_200_OK)                                                                                            
        self.assertEqual(response.data['mode'], 'extractive')                                                                                                 
        self.assertIn('Virtual nodes', response.data['answer'])                                                                                               
        self.assertGreaterEqual(len(response.data['followUpPrompts']), 1)                                                                                     
                                                                                                                                                                
    @patch('curriculum.views.generate_completion')                                                                                                            
    def test_gateway_failure_returns_503(self, mock_generate):                                                                                                
        mock_generate.side_effect = AiGatewayError("Provider down")                                                                                           
                                                                                                                                                                
        response = self.client.post(                                                                                                                          
            self.ask_url,                                                                                                                                     
            {'question': 'What is consistent hashing?'},                                                                                                      
            format='json',                                                                                                                                    
        )                                                                                                                                                     
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE) 