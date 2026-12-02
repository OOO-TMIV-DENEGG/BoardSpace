from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Event, Game, Profile, Registration, Table
from .services import (
    MIN_PLAYER_GAME_LEAD_DAYS,
    available_hosts,
    available_tables,
    validate_slot,
)


def validate_by_phone(phone):
    """Телефон должен быть уникальным среди пользователей"""
    if User.objects.filter(profile__phone=phone).exists():
        raise ValidationError("Пользователь с таким телефоном уже зарегистрирован.")


class ProfileEditForm(forms.ModelForm):
    """Редактирование профиля: email по желанию, имя и дата рождения."""

    class Meta:
        model = Profile
        fields = ['birth_date']

    first_name = forms.CharField(max_length=150, required=False, label='Имя')
    last_name = forms.CharField(max_length=150, required=False, label='Фамилия')
    email = forms.EmailField(required=False, label='Email (необязательно)')

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.fields['first_name'].initial = self.user.first_name
        self.fields['last_name'].initial = self.user.last_name
        self.fields['email'].initial = self.user.email
        self.fields['birth_date'].widget = forms.DateInput(
            attrs={'type': 'date'}, format='%Y-%m-%d'
        )
        self.fields['birth_date'].input_formats = ['%Y-%m-%d']
        for name, field in self.fields.items():
            field.widget.attrs.setdefault('class', 'register-input')

    def save(self, commit=True):
        profile = super().save(commit=False)
        self.user.first_name = self.cleaned_data['first_name']
        self.user.last_name = self.cleaned_data['last_name']
        self.user.email = self.cleaned_data['email']
        if commit:
            self.user.save()
            profile.save()
        return profile


class RegistrationForm(forms.ModelForm):
    # Форма регистрации на мероприятие (гостевая запись)
    class Meta:
        model = Registration  # на основе какой модели
        fields = ['full_name', 'age', 'phone', 'email', 'comment']  # какие поля показать

        # Можно добавить стили к полям
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите ваше имя'
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ваш возраст'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+375 (29) 123-45-67'
            }),
        }


class PlayerGameForm(forms.Form):
    """Заявка игрока на создание своей игры."""

    HOST_MODE_CHOICES = [
        ('any', 'Без разницы — ведущего назначит клуб'),
        ('none', 'Без ведущего'),
        ('specific', 'Выбрать конкретного ведущего'),
    ]

    game = forms.ModelChoiceField(queryset=Game.objects.all(), label='Игра')
    date = forms.DateField(label='Дата', widget=forms.DateInput(attrs={'type': 'date'}))
    time = forms.TimeField(label='Время начала', widget=forms.TimeInput(attrs={'type': 'time'}))
    table = forms.ModelChoiceField(queryset=Table.objects.none(), label='Столик')
    max_seats = forms.IntegerField(min_value=1, max_value=30, label='Сколько мест')
    host_mode = forms.ChoiceField(
        choices=HOST_MODE_CHOICES, initial='any', label='Ведущий',
        widget=forms.RadioSelect,
    )
    host = forms.ModelChoiceField(
        queryset=User.objects.none(), required=False, label='Ведущий',
    )
    is_public = forms.BooleanField(
        required=False, initial=True, label='Открыть игру для всех',
        help_text='Если выключить, игру увидят только приглашённые друзья.',
    )
    friends = forms.CharField(
        required=False, label='Друзья',
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Имя, +375 (29) 123-45-67\nИмя, +375 (33) 765-43-21',
        }),
        help_text='По одному человеку в строке: имя и телефон через запятую.',
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.fields['table'].queryset = Table.objects.filter(is_active=True)
        self.fields['game'].empty_label = 'Выберите игру'
        self.fields['table'].empty_label = 'Выберите столик'
        self.fields['host'].empty_label = 'Выберите ведущего'
        self.fields['max_seats'].initial = 8
        self.fields['host'].queryset = (
            User.objects.filter(profile__is_host=True, is_active=True)
            .select_related('profile')
            .order_by('first_name', 'username')
        )
        for name, field in self.fields.items():
            if name in ('host_mode', 'is_public'):
                continue
            css = 'form-control'
            if isinstance(field.widget, forms.Textarea):
                css = 'form-control form-textarea'
            field.widget.attrs.setdefault('class', css)

    def clean(self):
        cleaned = super().clean()
        game = cleaned.get('game')
        date = cleaned.get('date')
        time = cleaned.get('time')
        table = cleaned.get('table')
        max_seats = cleaned.get('max_seats')
        host_mode = cleaned.get('host_mode')
        host = cleaned.get('host')

        if not (game and date and time and table):
            return cleaned

        start = timezone.make_aware(timezone.datetime.combine(date, time))
        duration = game.duration_for_slot
        self.start = start
        self.duration = duration

        min_start = timezone.now() + timezone.timedelta(days=MIN_PLAYER_GAME_LEAD_DAYS)
        if start < min_start:
            self.add_error(
                'date',
                f'Игру нужно назначать минимум за {MIN_PLAYER_GAME_LEAD_DAYS} дня до начала.',
            )

        slot_error = validate_slot(start, duration)
        if slot_error:
            self.add_error('time', slot_error)

        if not available_tables(start, duration).filter(pk=table.pk).exists():
            self.add_error('table', 'Этот столик уже занят в выбранное время.')

        if max_seats and max_seats > table.seats:
            self.add_error('max_seats', f'Столик вмещает не больше {table.seats} человек.')

        if host_mode == 'specific':
            if not host:
                self.add_error('host', 'Выберите ведущего или режим «без разницы».')
            elif not available_hosts(start, duration).filter(pk=host.pk).exists():
                self.add_error('host', 'Этот ведущий занят в выбранное время.')

        return cleaned

    @property
    def needs_host(self):
        return self.cleaned_data.get('host_mode') == 'any'

    @property
    def selected_host(self):
        if self.cleaned_data.get('host_mode') == 'specific':
            return self.cleaned_data.get('host')
        return None
