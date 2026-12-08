"""Бизнес-логика: телефоны, занятость столиков и ведущих, приглашения."""
import re
from datetime import timedelta

from django.utils import timezone

from .models import Event, Profile, Registration, Table, User, normalize_phone

PHONE_RE = re.compile(r'^(\+375|80)\s?\(?(17|25|29|33|44)\)?\s?\d{3}[\s-]?\d{2}[\s-]?\d{2}$')

CLUB_OPEN_HOUR = 12
CLUB_CLOSE_HOUR = 23
MIN_PLAYER_GAME_LEAD_DAYS = 3
CLUB_LOCATION = 'Клуб BoardSpace, ул. Советская, 15'
ACTIVE_EVENT_STATUSES = ('pending', 'planned', 'ongoing')


def find_user_by_phone(phone):
    """Находит пользователя по нормализованному телефону."""
    key = normalize_phone(phone)
    if not key:
        return None
    profile = Profile.objects.select_related('user').filter(phone_key=key).first()
    return profile.user if profile else None


def link_guest_registrations(user):
    """Привязывает гостевые записи с тем же телефоном к аккаунту."""
    profile = Profile.objects.filter(user=user).only('phone').first()
    phone = profile.phone if profile else ''
    key = normalize_phone(phone)
    if not key:
        return 0
    return Registration.objects.filter(phone_key=key, user__isnull=True).update(user=user)


def event_end(event):
    return event.date_time + timedelta(minutes=event.duration)


def conflicting_events(*, start, duration, table=None, host=None, exclude_pk=None):
    """События, пересекающиеся по времени с указанным слотом."""
    end = start + timedelta(minutes=duration)
    qs = Event.objects.filter(
        status__in=ACTIVE_EVENT_STATUSES,
        date_time__lt=end,
    ).select_related('table', 'host', 'game')
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    if table is not None:
        qs = qs.filter(table=table)
    if host is not None:
        qs = qs.filter(host=host)
    return [e for e in qs if event_end(e) > start]


def table_is_free(table, start, duration, exclude_pk=None):
    return not conflicting_events(start=start, duration=duration, table=table, exclude_pk=exclude_pk)


def host_is_free(host, start, duration, exclude_pk=None):
    return not conflicting_events(start=start, duration=duration, host=host, exclude_pk=exclude_pk)


def available_tables(start, duration, exclude_pk=None):
    busy_ids = {
        e.table_id
        for e in conflicting_events(start=start, duration=duration, exclude_pk=exclude_pk)
        if e.table_id
    }
    return Table.objects.filter(is_active=True).exclude(id__in=busy_ids)


def available_hosts(start, duration, exclude_pk=None):
    busy_ids = {
        e.host_id
        for e in conflicting_events(start=start, duration=duration, exclude_pk=exclude_pk)
        if e.host_id
    }
    return (
        User.objects.filter(profile__is_host=True, is_active=True)
        .exclude(id__in=busy_ids)
        .select_related('profile')
        .order_by('first_name', 'username')
    )


def validate_slot(start, duration, *, allow_past=False):
    """Проверяет часы работы клуба. Возвращает текст ошибки или None."""
    if not allow_past and start < timezone.now():
        return 'Нельзя выбрать прошедшую дату и время.'
    end = start + timedelta(minutes=duration)
    if start.hour < CLUB_OPEN_HOUR:
        return f'Клуб открывается в {CLUB_OPEN_HOUR}:00.'
    if end.hour > CLUB_CLOSE_HOUR or (end.hour == CLUB_CLOSE_HOUR and end.minute > 0):
        return f'Игра должна закончиться до {CLUB_CLOSE_HOUR}:00.'
    return None


def parse_friends(text):
    """Разбирает строки «Имя, телефон» в список словарей."""
    result = []
    for raw_line in (text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ',' in line:
            name, phone = line.rsplit(',', 1)
        else:
            parts = line.split()
            if len(parts) < 2:
                continue
            name, phone = ' '.join(parts[:-1]), parts[-1]
        name = name.strip()
        phone = phone.strip()
        if not name or not phone:
            continue
        result.append({'name': name, 'phone': phone})
    return result


def create_invited_registrations(event, inviter, friends):
    """Создаёт записи друзей. Возвращает (создано, ошибки)."""
    created, errors = 0, []
    for friend in friends:
        phone = friend['phone']
        name = friend['name']
        if not PHONE_RE.match(phone):
            errors.append(f'{name}: неверный формат телефона {phone}')
            continue
        if event.seats_left() <= 0:
            errors.append(f'{name}: нет свободных мест')
            continue
        if Registration.objects.filter(event=event, phone_key=normalize_phone(phone)).exclude(
            status='cancelled'
        ).exists():
            errors.append(f'{name}: уже записан на эту игру')
            continue
        user = find_user_by_phone(phone)
        Registration.objects.create(
            event=event,
            user=user,
            full_name=user.get_full_name() or user.username if user else name,
            phone=phone,
            email=user.email if user else '',
            invited_by=inviter,
            paid_by='host',
        )
        created += 1
    return created, errors
