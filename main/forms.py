from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Registration


def validate_by_phone(phone):
    """Телефон должен быть уникальным среди пользователей"""
    if User.objects.filter(profile__phone=phone).exists():
        raise ValidationError("Пользователь с таким телефоном уже зарегистрирован.")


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
                'placeholder': '+7 (999) 123-45-67'
            }),
        }
