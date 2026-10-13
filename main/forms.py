from django import forms
from .models import Registration

class RegistrationForm(forms.ModelForm):
    # Форма регистрации на мероприятие*
    class Meta:
        model = Registration  # на основе какой модели
        fields = ['full_name', 'age', 'phone']  # какие поля показать
        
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