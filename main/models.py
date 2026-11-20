from django.db import models
from django.contrib.auth.models import User  # встроенная модель пользователей Django
from django.db.models.signals import post_save
from django.dispatch import receiver


# ============ ТАБЛИЦА PROFILES (Профили) ============
class Profile(models.Model):
    """Дополнительная информация о пользователе"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    phone = models.CharField(max_length=20, blank=True)   # телефон для связи
    birth_date = models.DateField(null=True, blank=True)  # дата рождения

    class Meta:
        db_table = 'profiles'
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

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
    age_limit = models.CharField(max_length=10, blank=True)  # возраст (12+ и т.п.)

    class Meta:
        db_table = 'games'  # имя таблицы в БД
        verbose_name = 'Игра'
        verbose_name_plural = 'Игры'

    def __str__(self):
        return self.title

    @property
    def image_url(self):
        """URL картинки или заглушка, если обложка не загружена"""
        if self.image:
            return self.image.url
        from django.conf import settings
        return f"{settings.STATIC_URL}main/img/game_placeholder.jpg"


# ============ ТАБЛИЦА EVENTS (Мероприятия) ============
class Event(models.Model):
    """Мероприятие — конкретная игровая сессия"""
    TYPE_CHOICES = [
        ('game_night', 'Игротека'),
        ('tournament', 'Турнир'),
        ('meetup', 'Офлайн-встреча'),
    ]
    STATUS_CHOICES = [
        ('planned', 'Запланирована'),
        ('ongoing', 'Идёт'),
        ('done', 'Прошла'),
        ('cancelled', 'Отменена'),
    ]

    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,             # если удалили игру — удалятся все её мероприятия
        related_name='events'                 # game.events.all() — все мероприятия этой игры
    )
    host = models.ForeignKey(
        User,                                 # используем встроенную модель User
        on_delete=models.CASCADE,
        related_name='hosted_events'          # user.hosted_events.all() — мероприятия, где он хост
    )
    date_time = models.DateTimeField()        # дата и время
    max_seats = models.IntegerField()         # макс. мест
    table_info = models.CharField(max_length=50, blank=True)  # информация о столе
    event_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='game_night')  # тип
    location = models.CharField(max_length=150, blank=True)   # место проведения
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')  # статус

    class Meta:
        db_table = 'events'
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'
        ordering = ['date_time']

    def __str__(self):
        return f"{self.game.title} — {self.date_time}"

    def seats_left(self):
        """Сколько мест осталось"""
        registered = self.registrations.filter(status__in=['registered', 'attended']).count()
        return self.max_seats - registered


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
    email = models.CharField(max_length=150, blank=True)
    comment = models.TextField(blank=True)                    # комментарий гостя
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='registered')
    created_at = models.DateTimeField(auto_now_add=True)  # автоматически при создании

    class Meta:
        db_table = 'registrations'
        verbose_name = 'Регистрация'
        verbose_name_plural = 'Регистрации'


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
