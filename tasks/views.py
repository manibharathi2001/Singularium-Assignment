from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import render
from .models import Task
from .serializers import TaskSerializer, TaskAnalysisSerializer
from .services import calculate_priority_score, detect_circular_dependencies

class AnalyzeTasksView(APIView):
    def post(self, request):
        serializer = TaskAnalysisSerializer(data=request.data, many=True)
        if serializer.is_valid():
            tasks_data = serializer.validated_data
            
            # Check for circular dependencies
            # Convert to format expected by detect_circular_dependencies (dicts)
            # serializer.validated_data is already a list of OrderedDicts
            
            cycles = detect_circular_dependencies(tasks_data)
            if cycles:
                return Response(
                    {"error": "Circular dependencies detected", "task_ids": cycles},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Calculate scores
            # Create a map for dependency lookup
            tasks_map = {t['id']: t for t in tasks_data}
            
            scored_tasks = []
            for task in tasks_data:
                score = calculate_priority_score(task, tasks_map)
                task_with_score = task.copy()
                task_with_score['priority_score'] = score
                scored_tasks.append(task_with_score)
            
            # Sort by score descending
            scored_tasks.sort(key=lambda x: x['priority_score'], reverse=True)
            
            return Response(scored_tasks)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class SuggestTasksView(APIView):
    def get(self, request):
        # Get all tasks from DB
        tasks = Task.objects.all()
        
        # Calculate scores
        scored_tasks = []
        for task in tasks:
            # We need to pass the object itself to calculate_priority_score
            # The service handles model instances
            score = calculate_priority_score(task)
            scored_tasks.append({
                "task": TaskSerializer(task).data,
                "priority_score": score,
                "explanation": self._generate_explanation(task, score)
            })
            
        # Sort and take top 3
        scored_tasks.sort(key=lambda x: x['priority_score'], reverse=True)
        top_3 = scored_tasks[:3]
        
        return Response(top_3)

    def _generate_explanation(self, task, score):
        reasons = []
        # Urgency
        from datetime import date
        if task.due_date <= date.today():
            reasons.append("It is due today or overdue.")
        
        # Importance
        if task.importance >= 8:
            reasons.append("It has high importance.")
            
        # Effort
        if task.estimated_hours <= 2:
            reasons.append("It is a quick win.")
            
        # Dependencies
        if task.task_set.exists():
            reasons.append("Other tasks depend on it.")
            
        return " ".join(reasons)

def index(request):
    return render(request, 'index.html')
