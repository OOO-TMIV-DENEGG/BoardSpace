"""Кастомная админ-панель BoardSpace (/panel/)."""
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Event, Game, Profile, Registration, Rule, Table
from .panel_forms import EventForm, GameForm, RequestReviewForm, TableForm
from .services import available_hosts


def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def _paginate(request, queryset, per_page=20):
    return Paginator(queryset, per_page).get_page(request.GET.get('page'))


@staff_required
def dashboard(request):
    now = timezone.now()
    upcoming = (
        Event.objects.filter(status='planned', date_time__gte=now)
        .select_related('game', 'host', 'table')
        .order_by('date_time')
    )
    pending = (
        Event.objects.filter(status='pending')
        .select_related('game', 'created_by', 'table')
        .order_by('date_time')
    )
    host_paid = (
        Registration.objects.filter(
            status='registered', paid_by='host',
            event__status='planned', event__date_time__gte=now,
        )
        .select_related('event', 'event__game')
    )
    stats = {
        'games': Game.objects.count(),
        'upcoming': upcoming.count(),
        'pending': pending.count(),
        'registrations': Registration.objects.filter(
            status='registered', event__date_time__gte=now,
        ).count(),
        'host_due': sum((r.event.effective_price for r in host_paid), 0),
        'calls': Registration.objects.filter(
            event__status='planned', event__is_public=True,
            event__date_time__range=(now, now + timedelta(hours=36)),
        ).filter(Q(is_confirmed=False) | Q(user__isnull=True)).count(),
    }
    context = {
        'stats': stats,
        'upcoming': upcoming[:6],
        'pending': pending[:6],
        'section': 'dashboard',
    }
    return render(request, 'panel/dashboard.html', context)


# ============ ИГРЫ ============

@staff_required
def games(request):
    qs = Game.objects.all().order_by('title')
    q = request.GET.get('q', '').strip()
    genre = request.GET.get('genre', '')
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if genre:
        qs = qs.filter(genre=genre)
    return render(request, 'panel/games.html', {
        'page': _paginate(request, qs),
        'q': q,
        'genre': genre,
        'genres': Game.GENRE_CHOICES,
        'section': 'games',
    })


@staff_required
def game_form(request, pk=None):
    game = get_object_or_404(Game, pk=pk) if pk else None
    form = GameForm(request.POST or None, request.FILES or None, instance=game)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Игра сохранена.')
        return redirect('panel_games')
    return render(request, 'panel/game_form.html', {
        'form': form, 'game': game, 'section': 'games',
    })


@staff_required
@require_POST
def game_delete(request, pk):
    game = get_object_or_404(Game, pk=pk)
    game.delete()
    messages.success(request, 'Игра удалена.')
    return redirect('panel_games')


# ============ МЕРОПРИЯТИЯ ============

@staff_required
def events(request):
    qs = Event.objects.select_related('game', 'host', 'table', 'created_by')
    status = request.GET.get('status', '')
    origin = request.GET.get('origin', '')
    q = request.GET.get('q', '').strip()
    if status:
        qs = qs.filter(status=status)
    if origin:
        qs = qs.filter(origin=origin)
    if q:
        qs = qs.filter(Q(game__title__icontains=q) | Q(location__icontains=q))
    return render(request, 'panel/events.html', {
        'page': _paginate(request, qs),
        'status': status,
        'origin': origin,
        'q': q,
        'statuses': Event.STATUS_CHOICES,
        'origins': Event.ORIGIN_CHOICES,
        'section': 'events',
    })


@staff_required
def event_form(request, pk=None):
    event = get_object_or_404(Event, pk=pk) if pk else None
    form = EventForm(request.POST or None, instance=event)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Мероприятие сохранено.')
        return redirect('panel_events')
    return render(request, 'panel/event_form.html', {
        'form': form, 'event': event, 'section': 'events',
    })


@staff_required
@require_POST
def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk)
    event.delete()
    messages.success(request, 'Мероприятие удалено.')
    return redirect('panel_events')


# ============ ЗАЯВКИ ИГРОКОВ ============

@staff_required
def requests_list(request):
    qs = (
        Event.objects.filter(status='pending')
        .select_related('game', 'created_by', 'table', 'host')
        .order_by('date_time')
    )
    return render(request, 'panel/requests.html', {
        'page': _paginate(request, qs),
        'section': 'requests',
    })


@staff_required
def request_detail(request, pk):
    event = get_object_or_404(
        Event.objects.select_related('game', 'created_by', 'table', 'host'), pk=pk
    )
    form = RequestReviewForm(request.POST or None, event=event)
    registrations = event.registrations.select_related('user').order_by('created_at')

    if request.method == 'POST' and form.is_valid():
        action = request.POST.get('action')
        if action == 'reject':
            event.status = 'cancelled'
            event.save(update_fields=['status'])
            messages.warning(request, 'Заявка отклонена.')
            return redirect('panel_requests')

        host = form.cleaned_data.get('host')
        if host and not available_hosts(
            event.date_time, event.duration, exclude_pk=event.pk
        ).filter(pk=host.pk).exists():
            messages.error(request, 'Этот ведущий уже занят в выбранное время.')
        else:
            event.host = host
            event.needs_host = False
            event.status = 'planned'
            event.save(update_fields=['host', 'needs_host', 'status'])
            messages.success(request, 'Заявка подтверждена и опубликована в афише.')
            return redirect('panel_requests')

    return render(request, 'panel/request_detail.html', {
        'event': event,
        'form': form,
        'registrations': registrations,
        'section': 'requests',
    })


# ============ ЗАПИСИ ============

@staff_required
def registrations(request):
    qs = Registration.objects.select_related('event', 'event__game', 'user')
    event_id = request.GET.get('event', '')
    status = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()
    if event_id:
        qs = qs.filter(event_id=event_id)
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(full_name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q)
        )
    return render(request, 'panel/registrations.html', {
        'page': _paginate(request, qs.order_by('-created_at')),
        'events': Event.objects.order_by('-date_time')[:50],
        'event_id': event_id,
        'status': status,
        'q': q,
        'statuses': Registration.STATUS_CHOICES,
        'section': 'registrations',
    })


@staff_required
@require_POST
def registration_action(request, pk):
    reg = get_object_or_404(Registration, pk=pk)
    action = request.POST.get('action')
    if action == 'confirm':
        reg.is_confirmed = True
        reg.confirmed_at = timezone.now()
        reg.save(update_fields=['is_confirmed', 'confirmed_at'])
        messages.success(request, 'Запись подтверждена.')
    elif action == 'attended':
        reg.status = 'attended'
        reg.is_confirmed = True
        reg.save(update_fields=['status', 'is_confirmed'])
        messages.success(request, 'Отмечено «посетил».')
    elif action == 'no_show':
        reg.status = 'no_show'
        reg.save(update_fields=['status'])
        messages.warning(request, 'Отмечено «не пришёл».')
    elif action == 'cancel':
        reg.status = 'cancelled'
        reg.save(update_fields=['status'])
        messages.warning(request, 'Запись отменена, место освобождено.')
    return redirect(request.POST.get('next') or 'panel_registrations')


# ============ ОБЗВОН ============

@staff_required
def calls(request):
    now = timezone.now()
    events_qs = (
        Event.objects.filter(
            status='planned', is_public=True,
            date_time__range=(now, now + timedelta(hours=36)),
        )
        .select_related('game', 'table', 'host')
        .order_by('date_time')
    )
    rows = []
    for event in events_qs:
        regs = (
            event.registrations
            .filter(status='registered')
            .filter(Q(is_confirmed=False) | Q(user__isnull=True))
            .order_by('created_at')
        )
        if regs.exists():
            rows.append({'event': event, 'registrations': regs})
    return render(request, 'panel/calls.html', {
        'rows': rows,
        'section': 'calls',
    })


# ============ ОПЛАТЫ ============

@staff_required
def payments(request):
    now = timezone.now()
    events_qs = (
        Event.objects.filter(status='planned', date_time__gte=now)
        .select_related('game', 'host')
        .order_by('date_time')
    )
    rows = []
    for event in events_qs:
        regs = event.registrations.filter(status='registered')
        host_paid = regs.filter(paid_by='host').count()
        self_paid = regs.filter(paid_by='self').count()
        rows.append({
            'event': event,
            'host_paid': host_paid,
            'self_paid': self_paid,
            'host_total': event.effective_price * host_paid,
            'total': event.effective_price * (host_paid + self_paid),
        })
    return render(request, 'panel/payments.html', {
        'rows': rows,
        'section': 'payments',
    })


# ============ ПРАВИЛА ============

@staff_required
def rules(request):
    return render(request, 'panel/rules.html', {
        'rules': Rule.objects.all(),
        'section': 'rules',
    })


@staff_required
@require_POST
def rule_delete(request, pk):
    get_object_or_404(Rule, pk=pk).delete()
    messages.success(request, 'Правило удалено.')
    return redirect('panel_rules')


# ============ СТОЛЫ И ВЕДУЩИЕ ============

@staff_required
def settings_view(request):
    table_form = TableForm(request.POST or None, prefix='table')
    if request.method == 'POST' and request.POST.get('form') == 'table':
        if table_form.is_valid():
            table_form.save()
            messages.success(request, 'Столик добавлен.')
            return redirect('panel_settings')

    if request.method == 'POST' and request.POST.get('form') == 'host':
        user_id = request.POST.get('user')
        user = User.objects.filter(pk=user_id).first()
        if user:
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.is_host = True
            profile.save(update_fields=['is_host'])
            messages.success(request, f'{user.get_full_name() or user.username} — ведущий.')
        return redirect('panel_settings')

    if request.method == 'POST' and request.POST.get('form') == 'host_remove':
        user_id = request.POST.get('user')
        user = User.objects.filter(pk=user_id).first()
        if user:
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.is_host = False
            profile.save(update_fields=['is_host'])
            messages.success(request, 'Ведущий снят.')
        return redirect('panel_settings')

    if request.method == 'POST' and request.POST.get('form') == 'table_remove':
        table = Table.objects.filter(pk=request.POST.get('table')).first()
        if table:
            table.delete()
            messages.success(request, 'Столик удалён.')
        return redirect('panel_settings')

    hosts = (
        User.objects.filter(profile__is_host=True)
        .select_related('profile')
        .order_by('first_name', 'username')
    )
    return render(request, 'panel/settings.html', {
        'table_form': table_form,
        'tables': Table.objects.all(),
        'hosts': hosts,
        'users': User.objects.filter(profile__is_host=False).select_related('profile')[:100],
        'section': 'settings',
    })
