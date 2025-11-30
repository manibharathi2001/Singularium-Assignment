from django.urls import path
from .views import AnalyzeTasksView, SuggestTasksView, index

urlpatterns = [
    path('', index, name='index'),
    path('analyze/', AnalyzeTasksView.as_view(), name='analyze-tasks'),
    path('suggest/', SuggestTasksView.as_view(), name='suggest-tasks'),
]
