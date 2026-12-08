"""Создаёт профили для пользователей, у которых их нет."""
from django.db import migrations


def forwards(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Profile = apps.get_model('main', 'Profile')
    existing = set(Profile.objects.values_list('user_id', flat=True))
    missing = User.objects.exclude(id__in=existing).values_list('id', flat=True)
    Profile.objects.bulk_create([Profile(user_id=uid) for uid in missing])


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0007_data_tables_phones'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
