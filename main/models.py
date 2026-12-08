import re

from django.db import models
from django.contrib.auth.models import User  # встроенная модель пользователей Django
from django.db.models.signals import post_save
from django.dispatch import receiver


def normalize_phone(raw):
    """Приводит телефон к виду +375XXXXXXXXX (или '' если цифр нет)."""
    digits = re.sub(r'\D', '', raw or '')
    if digits.startswith('80') and len(digits) == 11:
        digits = '375' + digits[2:]
    elif len(digits) == 9:
        digits = '375' + digits
    if not digits:
        return ''
    return '+' + digits


# ============ ТАБЛИЦА PROFILES (Профили) ============
class Profile(models.Model):
    """Дополнительная информация о пользователе"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    phone = models.CharField(max_length=20, blank=True)   # телефон для связи
    phone_key = models.CharField(max_length=20, blank=True, unique=True, null=True)  # нормализованный телефон
    birth_date = models.DateField(null=True, blank=True)  # дата рождения
    is_host = models.BooleanField(default=False)          # ведущий клуба

    class Meta:
        db_table = 'profiles'
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def save(self, *args, **kwargs):
        self.phone_key = normalize_phone(self.phone) or None
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            kwargs['update_fields'] = set(update_fields) | {'phone_key'}
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Профиль: {self.user.username}"


# ============ ТАБЛИЦА GAMES (Игры) ============
class Game(models.Model):
    """Настольная игра"""
    GENRE_CHOICES = [
        ('strategy', 'Стратегия'),
        ('family', 'Семейная'),
        ('party', 'Вечеринка'),
        ('rpg', 'Ролевая'),
        ('coop', 'Кооперативная'),
    ]
    DIFFICULTY_CHOICES = [
        ('easy', 'Лёгкая'),
        ('medium', 'Средняя'),
        ('hard', 'Сложная'),
    ]

    title = models.CharField(max_length=200, unique=True)    # уникальное название
    description = models.TextField()                         # описание
    min_players = models.IntegerField()                      # мин. кол-во игроков
    max_players = models.IntegerField()                      # макс. кол-во игроков
    image = models.ImageField(upload_to='games/', blank=True, null=True)  # картинка
    genre = models.CharField(max_length=20, choices=GENRE_CHOICES, default='strategy')     # жанр
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='easy')  # сложность
    duration_min = models.IntegerField(null=True, blank=True)  # длительность партии, мин
    duration_max = models.IntegerField(null=True, blank=True)  # максимальная длительность, мин
    price = models.DecimalField(max_digits=7, decimal_places=2, default=0)  # стоимость участия, BYN
    age_limit = models.CharField(max_length=10, blank=True)  # возраст (12+ и т.п.)

    class Meta:
        db_table = 'games'  # имя таблицы в БД
        verbose_name = 'Игра'
        verbose_name_plural = 'Игры'

    def __str__(self):
        return self.title

    @property
    def duration_label(self):
        """'60–120 мин' / '60 мин' / '—'"""
        if self.duration_min and self.duration_max and self.duration_max != self.duration_min:
            return f"{self.duration_min}–{self.duration_max} мин"
        if self.duration_min:
            return f"{self.duration_min} мин"
        if self.duration_max:
            return f"{self.duration_max} мин"
        return "—"

    @property
    def duration_for_slot(self):
        """Длительность для расчёта занятости столика, мин."""
        return self.duration_max or self.duration_min or 120

    @property
    def price_label(self):
        return "Бесплатно" if not self.price else f"{self.price:.0f} BYN"

    @property
    def next_event(self):
        """Ближайшая открытая игротека по этой игре."""
        from django.utils import timezone
        return (
            self.events
            .filter(status='planned', is_public=True, date_time__gte=timezone.now())
            .order_by('date_time')
            .first()
        )

    @property
    def image_url(self):
        """URL картинки или заглушка, если обложка не загружена"""
        if self.image:
            return self.image.url
        from django.conf import settings
        return f"{settings.STATIC_URL}main/img/game_placeholder.jpg"


# ============ ТАБЛИЦА TABLES (Столики клуба) ============
class Table(models.Model):
    """Игровой столик клуба (фиксированный список)"""
    name = models.CharField(max_length=50, unique=True)
    seats = models.IntegerField(default=8)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'tables'
        verbose_name = 'Столик'
        verbose_name_plural = 'Столики'
        ordering = ['name']

    def __str__(self):
        return self.name


# ============ ТАБЛИЦА EVENTS (Мероприятия) ============
class Event(models.Model):
    """Мероприятие — конкретная игровая сессия"""
    TYPE_CHOICES = [
        ('game_night', 'Игротека'),
        ('tournament', 'Турнир'),
        ('meetup', 'Офлайн-встреча'),
    ]
    STATUS_CHOICES = [
        ('pending', 'На модерации'),
        ('planned', 'Запланирована'),
        ('ongoing', 'Идёт'),
        ('done', 'Прошла'),
        ('cancelled', 'Отменена'),
    ]
    ORIGIN_CHOICES = [
        ('club', 'Игра клуба'),
        ('player', 'Кастомная игра'),
    ]

    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,             # если удалили игру — удалятся все её мероприятия
        related_name='events'                 # game.events.all() — все мероприятия этой игры
    )
    host = models.ForeignKey(
        User,                                 # используем встроенную модель User
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='hosted_events'          # user.hosted_events.all() — мероприятия, где он хост
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_events',        # мероприятия, созданные игроком
    )
    date_time = models.DateTimeField()        # дата и время
    duration_min = models.IntegerField(null=True, blank=True)  # длительность сессии, мин
    max_seats = models.IntegerField()         # макс. мест
    table = models.ForeignKey(
        Table,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='events',
    )
    event_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='game_night')  # тип
    origin = models.CharField(max_length=10, choices=ORIGIN_CHOICES, default='club')  # кто создал игру
    is_public = models.BooleanField(default=True)  # открыта ли запись для всех
    needs_host = models.BooleanField(default=False)  # игрок просит назначить ведущего
    price = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # переопределение цены
    location = models.CharField(max_length=150, blank=True)   # место проведения
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')  # статус

    class Meta:
        db_table = 'events'
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'
        ordering = ['date_time']

    def __str__(self):
        return f"{self.game.title} — {self.date_time}"

    @property
    def duration(self):
        return self.duration_min or self.game.duration_for_slot

    @property
    def end_time(self):
        from datetime import timedelta
        return self.date_time + timedelta(minutes=self.duration)

    @property
    def time_label(self):
        from django.utils import timezone
        start = timezone.localtime(self.date_time)
        end = timezone.localtime(self.end_time)
        return f"{start:%H:%M}–{end:%H:%M}"

    @property
    def is_player_game(self):
        return self.origin == 'player'

    @property
    def effective_price(self):
        """Цена: переопределение события, иначе цена игры (для игр игроков — 0)."""
        if self.price is not None:
            return self.price
        if self.origin == 'player':
            return 0
        return self.game.price

    @property
    def price_label(self):
        price = self.effective_price
        return "Бесплатно" if not price else f"{price:.0f} BYN"

    @property
    def host_label(self):
        if self.host:
            return self.host.get_full_name() or self.host.username
        if self.needs_host:
            return "Нужен ведущий"
        return "Без ведущего"

    def seats_left(self):
        """Сколько мест осталось"""
        registered = self.registrations.filter(status__in=['registered', 'attended']).count()
        return self.max_seats - registered

    @property
    def registered_count(self):
        return self.registrations.filter(status__in=['registered', 'attended']).count()


# ============ ТАБЛИЦА REGISTRATIONS (Регистрации) ============
class Registration(models.Model):
    """Регистрация пользователя на мероприятие"""
    STATUS_CHOICES = [
        ('registered', 'Записан'),
        ('attended', 'Посетил'),
        ('no_show', 'Не пришёл'),
        ('cancelled', 'Отменил'),
    ]

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'        # event.registrations.all() — все регистрации
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,                         # гость может быть без аккаунта
        related_name='registrations'        # user.registrations.all() — все регистрации пользователя
    )
    full_name = models.CharField(max_length=150)
    age = models.IntegerField(null=True, blank=True)
    phone = models.CharField(max_length=20)
    phone_key = models.CharField(max_length=20, blank=True, db_index=True)
    email = models.CharField(max_length=150, blank=True)
    comment = models.TextField(blank=True)                    # комментарий гостя
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='registered')
    is_confirmed = models.BooleanField(default=False)         # подтвердил запись в профиле
    confirmed_at = models.DateTimeField(null=True, blank=True)
    invited_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invited_registrations',
    )
    PAID_BY_CHOICES = [
        ('self', 'Участник'),
        ('host', 'Организатор'),
    ]
    paid_by = models.CharField(max_length=10, choices=PAID_BY_CHOICES, default='self')
    created_at = models.DateTimeField(auto_now_add=True)  # автоматически при создании

    class Meta:
        db_table = 'registrations'
        verbose_name = 'Регистрация'
        verbose_name_plural = 'Регистрации'

    def save(self, *args, **kwargs):
        self.phone_key = normalize_phone(self.phone)
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            kwargs['update_fields'] = set(update_fields) | {'phone_key'}
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} → {self.event}"

class Rule(models.Model):
    """Правила"""
    CATEGORY_CHOICES = [
        ('general', 'Общие'),
        ('behavior', 'Поведение'),
        ('booking', 'Запись'),
        ('games', 'Игротеки'),
    ]

    title = models.CharField(max_length=200, unique=True)
    description = models.TextField()
    points = models.TextField(blank=True)   # краткие пункты, по одному на строку
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    icon = models.CharField(max_length=255, default='main/img/dice_a.png')  # путь внутри static

    class Meta:
        db_table = 'rules'
        verbose_name = 'Правило'
        verbose_name_plural = 'Правила'

    def __str__(self):
        return self.title

    @property
    def points_list(self):
        """Список кратких пунктов (строки поля points)"""
        return [p.strip() for p in self.points.splitlines() if p.strip()]


# ============ ТАБЛИЦА SNAKE SCORES (Результаты змейки) ============
class SnakeScore(models.Model):
    """Результат партии в змейку (для таблицы лидеров)"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='snake_scores'
    )
    length = models.IntegerField()                           # длина змейки в конце партии
    points = models.IntegerField(default=0)                  # очки (сумма граней собранных костей)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'snake_scores'
        verbose_name = 'Результат змейки'
        verbose_name_plural = 'Результаты змейки'
        ordering = ['-length', '-points', 'created_at']

    def __str__(self):
        return f"{self.user.username}: {self.length} / {self.points}"

    @classmethod
    def leaders(cls, limit=10):
        """Топ игроков: лучшая партия каждого (длина, затем очки), по убыванию"""
        best_by_user = {}
        for s in cls.objects.select_related('user'):
            cur = best_by_user.get(s.user_id)
            if cur is None or (s.length, s.points) > (cur.length, cur.points):
                best_by_user[s.user_id] = s
        ranked = sorted(
            best_by_user.values(),
            key=lambda s: (s.length, s.points),
            reverse=True,
        )[:limit]
        return [
            {
                'user_id': s.user_id,
                'name': s.user.get_full_name() or s.user.username,
                'length': s.length,
                'points': s.points,
            }
            for s in ranked
        ]


# Автоматическое создание профиля при регистрации пользователя
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)
