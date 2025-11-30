from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from datetime import date, timedelta
from .models import Task
from .services import calculate_priority_score, detect_circular_dependencies

class AlgorithmTests(TestCase):
    def test_priority_score_calculation(self):
        # 1. Urgency
        today = date.today()
        task_overdue = {'due_date': str(today - timedelta(days=1)), 'importance': 5, 'estimated_hours': 5}
        score_overdue = calculate_priority_score(task_overdue)
        # Urgency: 10, Imp: 5, Effort: 6 (11-5), Dep: 1 (0 deps) -> 10*0.4 + 5*0.3 + 6*0.2 + 1*0.1 = 4+1.5+1.2+0.1 = 6.8
        self.assertEqual(score_overdue, 6.8)

        # 2. Importance
        task_important = {'due_date': str(today + timedelta(days=20)), 'importance': 10, 'estimated_hours': 5}
        score_important = calculate_priority_score(task_important)
        # Urgency: 1, Imp: 10, Effort: 6, Dep: 1 -> 0.4 + 3 + 1.2 + 0.1 = 4.7
        self.assertEqual(score_important, 4.7)

        # 3. Effort (Quick win)
        task_quick = {'due_date': str(today + timedelta(days=20)), 'importance': 5, 'estimated_hours': 1}
        score_quick = calculate_priority_score(task_quick)
        # Urgency: 1, Imp: 5, Effort: 10, Dep: 1 -> 0.4 + 1.5 + 2 + 0.1 = 4.0
        self.assertEqual(score_quick, 4.0)

    def test_circular_dependencies(self):
        # A -> B -> A
        tasks = [
            {'id': 1, 'dependencies': [2]},
            {'id': 2, 'dependencies': [1]},
        ]
        cycles = detect_circular_dependencies(tasks)
        self.assertTrue(1 in cycles or 2 in cycles)

        # No cycle
        tasks_ok = [
            {'id': 1, 'dependencies': []},
            {'id': 2, 'dependencies': [1]},
        ]
        cycles_ok = detect_circular_dependencies(tasks_ok)
        self.assertEqual(cycles_ok, [])

class APITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_analyze_endpoint(self):
        today = date.today()
        data = [
            {'id': 1, 'title': 'Task 1', 'due_date': str(today), 'estimated_hours': 5, 'importance': 5, 'dependencies': []},
            {'id': 2, 'title': 'Task 2', 'due_date': str(today + timedelta(days=10)), 'estimated_hours': 5, 'importance': 5, 'dependencies': []}
        ]
        response = self.client.post('/api/tasks/analyze/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Task 1 (due today) should have higher score than Task 2 (due later)
        self.assertTrue(response.data[0]['priority_score'] > response.data[1]['priority_score'])
        self.assertEqual(response.data[0]['id'], 1)

    def test_analyze_circular_dependency(self):
        data = [
            {'id': 1, 'title': 'Task 1', 'due_date': '2025-11-30', 'estimated_hours': 5, 'importance': 5, 'dependencies': [2]},
            {'id': 2, 'title': 'Task 2', 'due_date': '2025-11-30', 'estimated_hours': 5, 'importance': 5, 'dependencies': [1]}
        ]
        response = self.client.post('/api/tasks/analyze/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Circular dependencies detected', response.data['error'])

    def test_suggest_endpoint(self):
        # Create tasks in DB
        today = date.today()
        t1 = Task.objects.create(title="T1", due_date=today, estimated_hours=1, importance=10) # High score
        t2 = Task.objects.create(title="T2", due_date=today + timedelta(days=100), estimated_hours=10, importance=1) # Low score
        t3 = Task.objects.create(title="T3", due_date=today, estimated_hours=2, importance=8) # Medium-High
        t4 = Task.objects.create(title="T4", due_date=today + timedelta(days=50), estimated_hours=5, importance=5) # Medium
        
        response = self.client.get('/api/tasks/suggest/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3) # Should return top 3
        
        # T1 should be first
        self.assertEqual(response.data[0]['task']['title'], "T1")
        self.assertIn("explanation", response.data[0])
