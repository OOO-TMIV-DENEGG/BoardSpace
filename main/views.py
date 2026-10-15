from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Game, Event, Registration, Rule
from .forms import RegistrationForm

def rules(request):
    """Страница с правилами"""
    return render(request, 'main/rule_try.html')

def index(request):
    """Главная страница — показывает список мероприятий"""
    events = Event.objects.all().order_by('date_time')
    return render(request, 'main/event.html', {'events': events})


def game_list(request):
    """Список всех игр"""
    games = Game.objects.all()
    return render(request, 'main/game_list.html', {'games': games})


def event_detail(request, event_id):
    """Страница мероприятия с формой регистрации"""
    event = get_object_or_404(Event, id=event_id)
    registrations = event.registrations.all()
    seats_left = event.seats_left()
    
    # Если форма отправлена (POST-запрос)
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        
        if form.is_valid():
            # Создаём объект, но НЕ сохраняем сразу
            registration = form.save(commit=False)
            
            # Заполняем поля, которых нет в форме
            registration.event = event
            registration.user = request.user  # текущий пользователь
            
            # Теперь сохраняем в БД
            registration.save()
            
            # Сообщение об успехе
            messages.success(request, f'Вы успешно зарегистрированы на "{event.game.title}"!')
            
            # Перенаправляем на ту же страницу
            return redirect('event_detail', event_id=event.id)
    else:
        # Если просто зашли на страницу — пустая форма
        form = RegistrationForm()
    
    context = {
        'event': event,
        'registrations': registrations,
        'seats_left': seats_left,
        'form': form,
    }
    return render(request, 'main/event_detail.html', context)

def rules_list(request):
    """Список всех правил"""
    rules = Rule.objects.all().order_by('title')
    return render(request, 'main/rule_try.html', {'rules': rules})