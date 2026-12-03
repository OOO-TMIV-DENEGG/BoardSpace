"""Формы кастомной админ-панели."""
from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Event, Game, Table
from .services import (
    available_hosts,
    available_tables,
    validate_slot,
)


class StyledModelForm(forms.ModelForm):
    """Добавляет единый класс полям панели."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, (forms.CheckboxInput, forms.RadioSelect)):
                continue
            field.widget.attrs.setdefault('class', 'panel-input')


class GameForm(StyledModelForm):
    class Meta:
        model = Game
        fields = [
            'title', 'description', 'min_players', 'max_players',
            'duration_min', 'duration_max', 'price', 'genre',
            'difficulty', 'age_limit', 'image',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }
        labels = {
            'title': 'Название',
            'description': 'Описание',
            'min_players': 'Мин. игроков',
            'max_players': 'Макс. игроков',
            'duration_min': 'Длительность от, мин',
            'duration_max': 'Длительность до, мин',
            'price': 'Цена, BYN',
            'genre': 'Жанр',
            'difficulty': 'Сложность',
            'age_limit': 'Возраст',
            'image': 'Обложка',
        }

    def clean(self):
        cleaned = super().clean()
        min_p = cleaned.get('min_players')
        max_p = cleaned.get('max_players')
        d_min = cleaned.get('duration_min')
        d_max = cleaned.get('duration_max')
        if min_p and max_p and min_p > max_p:
            self.add_error('max_players', 'Максимум игроков не может быть меньше минимума.')
        if d_min and d_max and d_min > d_max:
            self.add_error('duration_max', 'Максимальная длительность меньше минимальной.')
        return cleaned


class EventForm(StyledModelForm):
    """Клубное мероприятие (создаёт администратор)."""

    class Meta:
        model = Event
        fields = [
            'game', 'host', 'date_time', 'duration_min', 'max_seats',
            'table', 'event_type', 'location', 'price', 'status', 'is_public',
        ]
        widgets = {
            'date_time': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
            ),
        }
        labels = {
            'game': 'Игра',
            'host': 'Ведущий',
            'date_time': 'Дата и время',
            'duration_min': 'Длительность, мин',
            'max_seats': 'Сколько мест',
            'table': 'Столик',
            'event_type': 'Тип мероприятия',
            'location': 'Место проведения',
            'price': 'Цена, BYN (пусто — из игры)',
            'status': 'Статус',
            'is_public': 'Открыта для всех',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date_time'].input_formats = ['%Y-%m-%dT%H:%M']
        self.fields['host'].queryset = (
            User.objects.filter(profile__is_host=True, is_active=True)
            .select_related('profile')
            .order_by('first_name', 'username')
        )
        self.fields['host'].required = not (self.instance.pk and self.instance.origin == 'player')
        self.fields['table'].queryset = Table.objects.filter(is_active=True)
        self.fields['status'].choices = [
            c for c in Event.STATUS_CHOICES if c[0] != 'pending'
        ]

    def clean(self):
        cleaned = super().clean()
        game = cleaned.get('game')
        start = cleaned.get('date_time')
        duration = cleaned.get('duration_min') or (game.duration_for_slot if game else 120)
        table = cleaned.get('table')
        host = cleaned.get('host')
        if not (start and game):
            return cleaned

        slot_error = validate_slot(start, duration, allow_past=True)
        if slot_error:
            self.add_error('date_time', slot_error)

        exclude_pk = self.instance.pk if self.instance.pk else None
        if table and not available_tables(start, duration, exclude_pk=exclude_pk).filter(pk=table.pk).exists():
            self.add_error('table', 'Столик занят в это время.')

        if host and not available_hosts(start, duration, exclude_pk=exclude_pk).filter(pk=host.pk).exists():
            self.add_error('host', 'Ведущий занят в это время.')
        return cleaned

    def save(self, commit=True):
        event = super().save(commit=False)
        if not event.pk:
            event.origin = 'club'
            event.needs_host = False
            event.created_by = None
        if commit:
            event.save()
        return event


class RequestReviewForm(forms.Form):
    """Подтверждение заявки игрока и назначение ведущего."""

    host = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        label='Назначить ведущего',
        empty_label='Без ведущего',
    )

    def __init__(self, *args, **kwargs):
        self.event = kwargs.pop('event')
        super().__init__(*args, **kwargs)
        self.fields['host'].queryset = available_hosts(
            self.event.date_time, self.event.duration, exclude_pk=self.event.pk
        )
        self.fields['host'].widget.attrs.setdefault('class', 'panel-input')
        if self.event.host_id:
            self.initial['host'] = self.event.host_id


class TableForm(forms.ModelForm):
    class Meta:
        model = Table
        fields = ['name', 'seats', 'is_active']
        widgets = {'seats': forms.NumberInput(attrs={'min': 1, 'max': 40})}
        labels = {'name': 'Название', 'seats': 'Мест', 'is_active': 'Активен'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs.setdefault('class', 'panel-input')
