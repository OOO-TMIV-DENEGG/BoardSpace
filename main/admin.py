from django.contrib import admin
from django import forms
from django.utils import timezone

from .models import Game, Event, Registration, Rule, Profile, SnakeScore, Table

LOCATION_DEFAULT = 'Клуб BoardSpace, ул. Советская, 15'


# ============ ИГРЫ ============

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'genre', 'difficulty', 'min_players', 'max_players',
        'duration_min', 'duration_max', 'price', 'age_limit',
    )
    list_filter = ('genre', 'difficulty')
    search_fields = ('title', 'description')
    list_per_page = 20


# ============ РЕГИСТРАЦИИ (инлайн + отдельная таблица) ============

class RegistrationInline(admin.TabularInline):
    model = Registration
    extra = 0
    fields = ('full_name', 'phone', 'email', 'user', 'status', 'is_confirmed', 'paid_by', 'created_at')
    readonly_fields = ('created_at',)
    autocomplete_fields = ('user',)


# ============ МЕРОПРИЯТИЯ ============

class EventAdminForm(forms.ModelForm):
    """Форма события с подсказкой адреса клуба"""

    class Meta:
        model = Event
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        location = self.fields['location']
        location.widget.attrs['placeholder'] = LOCATION_DEFAULT
        if not self.instance.pk and not location.initial:
            location.initial = LOCATION_DEFAULT  # подставляется для нового события


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    form = EventAdminForm
    list_display = (
        'game', 'event_type', 'origin', 'status', 'date_time', 'host',
        'table', 'location', 'seats_short',
    )
    list_filter = ('event_type', 'origin', 'status', 'game')
    search_fields = ('game__title', 'host__username', 'location')
    date_hierarchy = 'date_time'
    inlines = [RegistrationInline]
    list_per_page = 20

    def seats_short(self, obj):
        return f"{obj.registrations.count()} / {obj.max_seats}"
    seats_short.short_description = 'Занято мест'


# ============ РЕГИСТРАЦИИ ============

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = (
        'full_name', 'event', 'user', 'phone', 'status',
        'is_confirmed', 'paid_by', 'created_at',
    )
    list_filter = ('status', 'paid_by', 'is_confirmed', 'event')
    search_fields = ('full_name', 'phone', 'email')
    date_hierarchy = 'created_at'
    actions = ['mark_attended', 'mark_no_show']
    list_per_page = 25

    @admin.action(description='Отметить «посетил»')
    def mark_attended(self, request, queryset):
        updated = queryset.update(status='attended')
        self.message_user(request, f"Обновлено записей: {updated}")

    @admin.action(description='Отметить «не пришёл»')
    def mark_no_show(self, request, queryset):
        updated = queryset.update(status='no_show')
        self.message_user(request, f"Обновлено записей: {updated}")


# ============ СТОЛИКИ ============

@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ('name', 'seats', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)


# ============ ПРАВИЛА ============

@admin.register(Rule)
class RuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category')
    list_filter = ('category',)
    search_fields = ('title', 'description')


# ============ ПРОФИЛИ ============

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'birth_date', 'is_host')
    list_filter = ('is_host',)
    search_fields = ('user__username', 'user__first_name', 'phone')


# ============ РЕЗУЛЬТАТЫ ЗМЕЙКИ ============

@admin.register(SnakeScore)
class SnakeScoreAdmin(admin.ModelAdmin):
    list_display = ('user', 'length', 'points', 'created_at')
    list_filter = ('user',)
    date_hierarchy = 'created_at'
    search_fields = ('user__username', 'user__first_name')


# ============ ОФОРМЛЕНИЕ АДМИНКИ ============

admin.site.site_header = 'BoardSpace — админ-панель'
admin.site.site_title = 'BoardSpace'
admin.site.index_title = 'Управление клубом настольных игр'


