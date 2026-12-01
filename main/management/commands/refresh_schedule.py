"""Сдвигает прошедшие запланированные игры на будущие даты (для демо)."""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from main.models import Event
from main.services import conflicting_events


class Command(BaseCommand):
    help = 'Переносит прошедшие запланированные мероприятия на ближайшие недели.'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=7,
                            help='Шаг переноса в днях (по умолчанию 7).')

    def handle(self, *args, **options):
        step = options['days']
        now = timezone.localtime()
        moved = 0

        for event in Event.objects.filter(status='planned', date_time__lt=now).order_by('date_time'):
            new_dt = event.date_time
            while new_dt < now + timedelta(hours=2):
                new_dt += timedelta(days=step)

            # не ставим на занятый столик
            for _ in range(52):
                conflicts = conflicting_events(
                    start=new_dt,
                    duration=event.duration,
                    table=event.table,
                    exclude_pk=event.pk,
                )
                if not conflicts:
                    break
                new_dt += timedelta(days=step)

            event.date_time = new_dt
            event.save(update_fields=['date_time'])
            moved += 1

        upcoming = Event.objects.filter(status='planned', date_time__gte=now).count()
        self.stdout.write(self.style.SUCCESS(
            f'Перенесено мероприятий: {moved}. Ближайших игротек: {upcoming}.'
        ))
