from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'), 
    path('games/', views.game_list, name='game_list'),
    path('events/<int:event_id>/', views.event_detail, name='event_detail'),
    path('rules/', views.rules_list, name='rules'),      # ← ОБЯЗАТЕЛЬНО name='rules'
    path('rule_try/', views.rules_list, name='rule_try'),  # ← изменили на rules_list
]