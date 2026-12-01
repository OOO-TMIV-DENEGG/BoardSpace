from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Profile, Registration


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
                'placeholder': '+7 (999) 123-45-67'
            }),
        }
