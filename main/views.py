import secrets

from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import RegistrationForm, ProfileEditForm, PlayerGameForm
from .models import Game, Event, Registration, Rule, Profile, SnakeScore, normalize_phone
from .services import (
    CLUB_LOCATION,
    PHONE_RE,
    available_hosts,
    available_tables,
    create_invited_registrations,
    find_user_by_phone,
    link_guest_registrations,
    parse_friends,
    validate_slot,
)


def index(request):
    """Главная страница (Афиша)"""
    now = timezone.now()
    events = (
        Event.objects
        .filter(status='planned', is_public=True, date_time__gte=now)
        .select_related('game', 'host', 'table')
    )
    upcoming = events[:1]
    popular_games = Game.objects.all()[:8]
    context = {
        'events': events,
        'upcoming': upcoming,
        'popular_games': popular_games,
    }
    return render(request, 'main/index.html', context)


def library(request):
    """Страница с играми"""
    games = Game.objects.all()
    return render(request, 'main/library.html', {'games': games})


def about(request):
    """Страница «О клубе»"""
    return render(request, 'main/about.html')


def rules(request):
    """Страница с правилами"""
    rules_list = Rule.objects.all()
    return render(request, 'main/rules.html', {'rules': rules_list})


def contacts(request):
    """Страница контактов"""
    return render(request, 'main/contacts.html')


def snake(request):
    """Мини-игра «Змейка» — убить время до игротеки"""
    leaders = SnakeScore.leaders()
    return render(request, 'main/snake.html', {'leaders': leaders})


@login_required
@require_POST
def snake_score(request):
    """Сохранение результата партии змейки (авторизованные)"""
    try:
        length = int(request.POST.get('length', ''))
        points = int(request.POST.get('points', ''))
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Некорректный результат'}, status=400)
    if not (0 <= length <= 10000) or not (0 <= points <= 100000):
        return JsonResponse({'ok': False, 'error': 'Некорректный результат'}, status=400)

    SnakeScore.objects.create(user=request.user, length=length, points=points)
    leaders = SnakeScore.leaders()
    me_pos = next((i + 1 for i, l in enumerate(leaders) if l['user_id'] == request.user.id), None)
    return JsonResponse({'ok': True, 'position': me_pos, 'leaders': leaders})


@login_required
def profile(request):
    """Личный кабинет: будущие записи + история игр"""
    now = timezone.now()
    Profile.objects.get_or_create(user=request.user)
    link_guest_registrations(request.user)
    my_regs = (
        Registration.objects
        .filter(user=request.user)
        .select_related('event', 'event__game', 'event__host', 'event__table')
    )
    upcoming_regs = my_regs.filter(
        event__date_time__gte=now, event__status='planned', status='registered'
    ).order_by('event__date_time')
    history_regs = my_regs.filter(
        event__date_time__lt=now
    ).exclude(status='cancelled').order_by('-event__date_time')
    visited_regs = history_regs.filter(status='attended')
    days_in_club = max((timezone.now() - request.user.date_joined).days, 0)
    created_events = (
        Event.objects
        .filter(created_by=request.user)
        .select_related('game', 'table', 'host')
        .order_by('-date_time')
    )
    context = {
        'upcoming_regs': upcoming_regs,
        'history_regs': history_regs,
        'active_count': upcoming_regs.count(),
        'pending_count': upcoming_regs.filter(is_confirmed=False).count(),
        'total_count': my_regs.exclude(status='cancelled').count(),
        'visited_count': visited_regs.count(),
        'days_in_club': days_in_club,
        'created_events': created_events,
    }
    return render(request, 'main/profile.html', context)


@login_required
def profile_edit(request):
    """Редактирование профиля: имя, email (по желанию), дата рождения."""
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён.')
            return redirect('profile')
    else:
        form = ProfileEditForm(instance=profile, user=request.user)
    return render(request, 'main/profile_edit.html', {'form': form})


# ============ ИГРЫ ИГРОКОВ ============

@login_required
def player_game_create(request):
    """Заявка на создание своей игры (уходит на модерацию)."""
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = PlayerGameForm(request.POST, user=request.user)
        if form.is_valid():
            data = form.cleaned_data
            game = data['game']
            event = Event.objects.create(
                game=game,
                host=form.selected_host,
                created_by=request.user,
                date_time=form.start,
                duration_min=form.duration,
                max_seats=data['max_seats'],
                table=data['table'],
                event_type='game_night',
                origin='player',
                is_public=data['is_public'],
                needs_host=form.needs_host,
                location=CLUB_LOCATION,
                status='pending',
            )
            Registration.objects.create(
                event=event,
                user=request.user,
                full_name=request.user.get_full_name() or request.user.username,
                phone=getattr(profile, 'phone', ''),
                email=request.user.email,
                paid_by='self',
            )
            friends = parse_friends(data.get('friends', ''))
            created, errors = create_invited_registrations(event, request.user, friends)
            messages.success(
                request,
                f'Заявка на «{game.title}» отправлена на модерацию. '
                f'Друзей записано: {created}.',
            )
            if errors:
                messages.warning(request, 'Не удалось записать: ' + '; '.join(errors))
            return redirect('profile')
    else:
        form = PlayerGameForm(
            user=request.user,
            initial={'is_public': True, 'host_mode': 'any'},
        )
    return render(request, 'main/player_game_create.html', {'form': form})


@login_required
def game_availability(request):
    """Свободные столики и ведущие для выбранной даты/времени."""
    date_str = request.GET.get('date', '')
    time_str = request.GET.get('time', '')
    game_id = request.GET.get('game', '')
    game = Game.objects.filter(pk=game_id).first() if game_id else None
    if not (date_str and time_str and game):
        return JsonResponse({'ok': False, 'error': 'Выберите игру, дату и время'}, status=400)
    try:
        start = timezone.make_aware(
            timezone.datetime.strptime(f'{date_str} {time_str}', '%Y-%m-%d %H:%M')
        )
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Некорректная дата или время'}, status=400)

    duration = game.duration_for_slot
    slot_error = validate_slot(start, duration)
    tables = available_tables(start, duration) if not slot_error else []
    hosts = available_hosts(start, duration) if not slot_error else []
    return JsonResponse({
        'ok': True,
        'duration': duration,
        'slot_error': slot_error,
        'tables': [{'id': t.id, 'name': t.name, 'seats': t.seats} for t in tables],
        'hosts': [
            {'id': u.id, 'name': u.get_full_name() or u.username} for u in hosts
        ],
    })


# ============ АУТЕНТИФИКАЦИЯ ============

@require_POST
def send_code(request):
    """Заглушка отправки SMS-кода: код хранится в сессии"""
    phone = (request.POST.get('phone') or '').strip()
    if not PHONE_RE.match(phone):
        return JsonResponse({'ok': False, 'error': 'Неверный формат телефона'}, status=400)
    if Profile.objects.filter(phone_key=normalize_phone(phone)).exists():
        return JsonResponse({'ok': False, 'error': 'Пользователь с таким телефоном уже зарегистрирован'}, status=400)

    code = f"{secrets.randbelow(9000) + 1000}"
    request.session['sms_code'] = code
    request.session['sms_phone'] = phone
    request.session['sms_sent_at'] = timezone.now().isoformat()
    # Демо-режим: настоящая SMS не отправляется, код возвращается клиенту
    return JsonResponse({'ok': True, 'demo_code': code})


@require_POST
def register(request):
    """Регистрация аккаунта: имя, телефон, пароль. Email — по желанию в профиле."""
    name = (request.POST.get('name') or '').strip()
    phone = (request.POST.get('phone') or '').strip()
    code = (request.POST.get('code') or '').strip()
    password = request.POST.get('password') or ''
    password2 = request.POST.get('password2') or ''

    if len(name) < 2:
        return JsonResponse({'ok': False, 'error': 'Введите имя (минимум 2 символа)'}, status=400)
    if not PHONE_RE.match(phone):
        return JsonResponse({'ok': False, 'error': 'Некорректный телефон. Формат +375 (XX) XXX-XX-XX'}, status=400)
    if len(password) < 6:
        return JsonResponse({'ok': False, 'error': 'Пароль должен быть не короче 6 символов'}, status=400)
    if password != password2:
        return JsonResponse({'ok': False, 'error': 'Пароли не совпадают'}, status=400)

    sent_code = request.session.get('sms_code')
    sent_phone = request.session.get('sms_phone')
    sent_at = request.session.get('sms_sent_at')
    if not sent_code or not sent_at:
        return JsonResponse({'ok': False, 'error': 'Сначала получите код'}, status=400)
    if normalize_phone(sent_phone) != normalize_phone(phone):
        return JsonResponse({'ok': False, 'error': 'Телефон не совпадает с тем, куда отправлен код'}, status=400)
    sent_time = timezone.datetime.fromisoformat(sent_at)
    if timezone.now() - sent_time > timezone.timedelta(minutes=10):
        return JsonResponse({'ok': False, 'error': 'Код истёк. Запросите новый'}, status=400)
    if code != sent_code:
        return JsonResponse({'ok': False, 'error': 'Неверный код. Проверьте и попробуйте снова'}, status=400)

    phone_key = normalize_phone(phone)
    if User.objects.filter(username=phone_key).exists():
        return JsonResponse({'ok': False, 'error': 'Пользователь с таким телефоном уже зарегистрирован'}, status=400)
    if Profile.objects.filter(phone_key=phone_key).exists():
        return JsonResponse({'ok': False, 'error': 'Пользователь с таким телефоном уже зарегистрирован'}, status=400)

    first_name = name.split(' ')[0]
    user = User.objects.create_user(
        username=phone_key,
        password=password,
        first_name=first_name,
        last_name=' '.join(name.split(' ')[1:]),
    )
    Profile.objects.update_or_create(user=user, defaults={'phone': phone})
    link_guest_registrations(user)
    request.session.pop('sms_code', None)
    request.session.pop('sms_phone', None)
    request.session.pop('sms_sent_at', None)
    auth_login(request, user, backend='main.backends.EmailOrUsernameBackend')
    return JsonResponse({'ok': True, 'name': user.first_name})


@require_POST
def login_view(request):
    """Вход по телефону или email и паролю"""
    phone = (request.POST.get('phone') or '').strip()
    email = (request.POST.get('email') or '').strip().lower()
    password = request.POST.get('password') or ''
    identifier = normalize_phone(phone) if phone else email
    if not identifier or not password:
        return JsonResponse({'ok': False, 'error': 'Укажите телефон или email и пароль'}, status=400)
    user = authenticate(request, username=identifier, password=password)
    if user is None and phone and email:
        user = authenticate(request, username=email, password=password)
    if user is None:
        return JsonResponse({'ok': False, 'error': 'Неверный телефон/email или пароль'}, status=400)
    link_guest_registrations(user)
    auth_login(request, user)
    return JsonResponse({'ok': True, 'name': user.first_name or user.username})


@require_POST
@login_required
def logout_view(request):
    """Выход"""
    auth_logout(request)
    return redirect('index')


# ============ ЗАПИСЬ НА ИГРУ ============

@require_POST
def booking(request):
    """Запись на мероприятие: авторизованный — 1 клик, гость — форма"""
    event_id = request.POST.get('event_id')
    if not event_id:
        return JsonResponse({'ok': False, 'error': 'Не указано мероприятие'}, status=400)
    event = get_object_or_404(Event, pk=event_id)

    now = timezone.now()
    if event.status != 'planned' or event.date_time < now:
        return JsonResponse({'ok': False, 'error': 'Запись на это мероприятие закрыта'}, status=400)
    if not event.is_public:
        return JsonResponse({'ok': False, 'error': 'Это приватная игра — запись только по приглашению организатора'}, status=400)
    if event.seats_left() <= 0:
        return JsonResponse({'ok': False, 'error': 'Свободных мест не осталось'}, status=400)

    if request.user.is_authenticated:
        # Запись в 1 клик: данные берём из аккаунта
        user = request.user
        full_name = (user.get_full_name() or user.username).strip()
        phone = getattr(user.profile, 'phone', '') if hasattr(user, 'profile') else ''
        if Registration.objects.filter(event=event, user=user).exclude(status='cancelled').exists():
            return JsonResponse({'ok': False, 'error': 'Вы уже записаны на эту игротеку'}, status=400)
        Registration.objects.create(
            event=event, user=user,
            full_name=full_name, phone=phone, email=user.email,
            paid_by='self',
        )
        return JsonResponse({'ok': True, 'message': f'Вы записаны на «{event.game.title}»! Подтвердите запись в профиле.'})

    # Гостевая запись через форму
    form = RegistrationForm(request.POST)
    if not form.is_valid():
        first_error = next(iter(form.errors.values()))[0]
        return JsonResponse({'ok': False, 'error': first_error}, status=400)
    data = form.cleaned_data
    phone = data['phone']
    email = data.get('email', '')
    if Registration.objects.filter(event=event, phone_key=normalize_phone(phone)).exclude(status='cancelled').exists():
        return JsonResponse({'ok': False, 'error': 'С этим телефоном уже есть запись на эту игротеку'}, status=400)
    Registration.objects.create(
        event=event, user=find_user_by_phone(phone),
        full_name=data['full_name'], phone=phone, email=email,
        age=data.get('age'), comment=data.get('comment', ''),
        paid_by='self',
    )
    return JsonResponse({'ok': True, 'message': f'Спасибо, {data["full_name"]}! Вы записаны на «{event.game.title}».'})


@require_POST
@login_required
def confirm_booking(request, reg_id):
    """Подтверждение записи в профиле."""
    reg = get_object_or_404(Registration, pk=reg_id, user=request.user)
    if reg.status == 'registered' and not reg.is_confirmed:
        reg.is_confirmed = True
        reg.confirmed_at = timezone.now()
        reg.save(update_fields=['is_confirmed', 'confirmed_at'])
        messages.success(request, 'Запись подтверждена. Ждём вас в клубе!')
    return redirect('profile')


@require_POST
@login_required
def cancel_booking(request, reg_id):
    """Отмена своей записи"""
    reg = get_object_or_404(Registration, pk=reg_id, user=request.user)
    if reg.status == 'registered':
        reg.status = 'cancelled'
        reg.save()
        messages.success(request, 'Запись отменена.')
    return redirect('profile')
