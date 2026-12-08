from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('library/', views.library, name='library'),
    path('about/', views.about, name='about'),
    path('rules/', views.rules, name='rules'),
    path('contacts/', views.contacts, name='contacts'),
    path('snake/', views.snake, name='snake'),
    path('snake/score/', views.snake_score, name='snake_score'),

    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('my-games/new/', views.player_game_create, name='player_game_create'),
    path('my-games/availability/', views.game_availability, name='game_availability'),
    path('accounts/send-code/', views.send_code, name='send_code'),
    path('accounts/register/', views.register, name='register'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/logout/', views.logout_view, name='logout'),

    path('booking/', views.booking, name='booking'),
    path('booking/<int:reg_id>/confirm/', views.confirm_booking, name='confirm_booking'),
    path('booking/<int:reg_id>/cancel/', views.cancel_booking, name='cancel_booking'),
]
