from django.contrib import admin
from .models import Game, Event, Registration

# здесь нужно регать модели

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('title', 'min_players', 'max_players')
    search_fields = ('title',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('game', 'host', 'date_time', 'max_seats', 'seats_left')
    list_filter = ('game', 'date_time')


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'event', 'user', 'age', 'phone', 'created_at')
    list_filter = ('event',)

@admin.register(Rules) #база правил
class RegistrationAdmin(admin.ModelAdmin):
    