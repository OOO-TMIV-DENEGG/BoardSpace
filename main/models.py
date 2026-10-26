from django.db import models
from django.contrib.auth.models import User  # встроенная модель пользователей Django
from django.core.validators import MinValueValidator


# ============ ТАБЛИЦА GAMES (Игры) ============
class Game(models.Model):
    """Настольная игра"""
    title = models.CharField(max_length=200, unique=True)    # уникальное название
    description = models.TextField()                         # описание
    min_players = models.IntegerField()                      # мин. кол-во игроков
    max_players = models.IntegerField()                      # макс. кол-во игроков
    image = models.CharField(max_length=255, blank=True)     # путь к картинке

    class Meta:
        db_table = 'games'  # имя таблицы в БД
        verbose_name = 'Игра'
        verbose_name_plural = 'Игры'

    def __str__(self):
        return self.title

    min_players = models.IntegerField(
        validators=[MinValueValidator(1)]
    )
    max_players = models.IntegerField(
        validators=[MinValueValidator(1)]
    )

    title = models.CharField(
        "Название",
        max_length=200,
        unique=True
    )

    description = models.TextField(
        "Описание"
    )

    min_players = models.IntegerField(
        "Минимум игроков"
    )

    max_players = models.IntegerField(
        "Максимум игроков"
    )

    image = models.CharField(
        "Изображение",
        max_length=255,
        blank=True
    )


# ============ ТАБЛИЦА EVENTS (Мероприятия) ============
class Event(models.Model):
    """Мероприятие — конкретная игровая сессия"""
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

    class Meta:
        db_table = 'events'
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'

    def __str__(self):
        return f"{self.game.title} — {self.date_time.strftime('%d.%m.%Y %H:%M')}"

    def seats_left(self):
        """Сколько мест осталось"""
        registered = self.registrations.count()
        return self.max_seats - registered

    max_seats = models.IntegerField(
        validators=[MinValueValidator(1)]
    )

    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="Игра"
    )

    host = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="hosted_events",
        verbose_name="Организатор"
    )

    date_time = models.DateTimeField(
        "Дата и время"
    )

    max_seats = models.IntegerField(
        "Максимум мест"
    )

    table_info = models.CharField(
        "Информация о столе",
        max_length=50,
        blank=True
    )

# ============ ТАБЛИЦА REGISTRATIONS (Регистрации) ============
class Registration(models.Model):
    """Регистрация пользователя на мероприятие"""
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'        # event.registrations.all() — все регистрации
    )
    user = models.ForeignKey( 
        User,
        on_delete=models.CASCADE,
        related_name='registrations'        # user.registrations.all() — все регистрации пользователя
    )
    full_name = models.CharField(max_length=150)
    age = models.IntegerField()
    phone = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)  # автоматически при создании

    class Meta:
        db_table = 'registrations'
        verbose_name = 'Регистрация'
        verbose_name_plural = 'Регистрации'
        # Один пользователь не может зарегистрироваться дважды на одно мероприятие
        unique_together = [['event', 'user']]

    
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="registrations",
        verbose_name="Мероприятие"
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="registrations",
        verbose_name="Пользователь"
    )

    full_name = models.CharField(
        "ФИО",
        max_length=150
    )

    age = models.IntegerField(
        "Возраст"
    )

    phone = models.CharField(
        "Телефон",
        max_length=20
    )

    created_at = models.DateTimeField(
        "Дата регистрации",
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.full_name} → {self.event}"

class Rule(models.Model):
    """Правила"""  # было "Правла"
    title = models.CharField(max_length=200, unique=True)
    description = models.TextField()

    class Meta:
        db_table = 'rules'
        verbose_name = 'Правило'
        verbose_name_plural = 'Правила'  # было 'Rukes'

    def __str__(self):
        return self.title

    title = models.CharField(
        "Название",
        max_length=200,
        unique=True
    )

    description = models.TextField(
        "Описание"
    )