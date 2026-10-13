from django.urls import path
from . import views

# urlpatterns = [
#     path('', views.index, name='index'),
# ]

urlpatterns = [
    path('', views.index, name='index'), 
    path('games/', views.game_list, name='game_list'),
    # path('events/', views.event_list, name='event_list'),
    path('events/<int:event_id>/', views.event_detail, name='event_detail'),
]