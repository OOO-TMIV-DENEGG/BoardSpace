"""Переносит текстовые столики в модель Table, заполняет phone_key и ведущих."""
import re

from django.db import migrations


def normalize_phone(raw):
    digits = re.sub(r'\D', '', raw or '')
    if digits.startswith('80') and len(digits) == 11:
        digits = '375' + digits[2:]
    elif len(digits) == 9:
        digits = '375' + digits
    return '+' + digits if digits else ''


TABLES = [
    ('Большой зал', 20),
    ('Стол «Марс»', 4),
    ('Стол «Равенлофт»', 6),
    ('Турнирный стол', 4),
    ('Уголок у окна', 5),
    ('Стол 1', 6),
    ('Стол 2', 6),
    ('Стол 3', 6),
    ('Стол 4', 6),
]


def forwards(apps, schema_editor):
    Table = apps.get_model('main', 'Table')
    Event = apps.get_model('main', 'Event')
    Profile = apps.get_model('main', 'Profile')
    Registration = apps.get_model('main', 'Registration')

    tables = {}
    for name, seats in TABLES:
        table, _ = Table.objects.get_or_create(name=name, defaults={'seats': seats})
        tables[name] = table

    for event in Event.objects.select_related('game'):
        if event.table_info in tables:
            event.table = tables[event.table_info]
        if not event.duration_min:
            event.duration_min = event.game.duration_min or 120
        event.save(update_fields=['table', 'duration_min'])

    # phone_key профилей (уникальный, дубликаты пропускаем)
    seen = set()
    for profile in Profile.objects.all():
        key = normalize_phone(profile.phone)
        if not key or key in seen:
            continue
        seen.add(key)
        profile.phone_key = key
        profile.save(update_fields=['phone_key'])

    # ведущие — те, у кого уже есть проведённые игры
    host_ids = set(Event.objects.exclude(host__isnull=True).values_list('host_id', flat=True))
    Profile.objects.filter(user_id__in=host_ids).update(is_host=True)

    # phone_key записей
    for reg in Registration.objects.all():
        reg.phone_key = normalize_phone(reg.phone)
        reg.save(update_fields=['phone_key'])

    # гостевые записи привязываем к найденным аккаунтам
    by_key = {p.phone_key: p.user_id for p in Profile.objects.exclude(phone_key__isnull=True)}
    for reg in Registration.objects.filter(user__isnull=True).exclude(phone_key=''):
        user_id = by_key.get(reg.phone_key)
        if user_id:
            reg.user_id = user_id
            reg.save(update_fields=['user'])


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0006_table_event_created_by_event_duration_min_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
