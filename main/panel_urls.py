from django.urls import path

from . import panel_views as views

urlpatterns = [
    path('', views.dashboard, name='panel_dashboard'),

    path('games/', views.games, name='panel_games'),
    path('games/new/', views.game_form, name='panel_game_create'),
    path('games/<int:pk>/edit/', views.game_form, name='panel_game_edit'),
    path('games/<int:pk>/delete/', views.game_delete, name='panel_game_delete'),

    path('events/', views.events, name='panel_events'),
    path('events/new/', views.event_form, name='panel_event_create'),
    path('events/<int:pk>/edit/', views.event_form, name='panel_event_edit'),
    path('events/<int:pk>/delete/', views.event_delete, name='panel_event_delete'),

    path('requests/', views.requests_list, name='panel_requests'),
    path('requests/<int:pk>/', views.request_detail, name='panel_request_detail'),

    path('registrations/', views.registrations, name='panel_registrations'),
    path('registrations/<int:pk>/action/', views.registration_action, name='panel_registration_action'),

    path('calls/', views.calls, name='panel_calls'),
    path('payments/', views.payments, name='panel_payments'),
    path('rules/', views.rules, name='panel_rules'),
    path('rules/<int:pk>/delete/', views.rule_delete, name='panel_rule_delete'),
    path('settings/', views.settings_view, name='panel_settings'),
]
