from django.contrib import admin
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.db.models import Count, F
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils import timezone

from .models import Game, Event, Registration, Rule


# =========================================================
# ОБЩИЕ НАСТРОЙКИ
# =========================================================

admin.site.site_header = "BoardSpace — панель управления"
admin.site.site_title = "BoardSpace Admin"
admin.site.index_title = "Панель администратора"


# =========================================================
# ОБЩИЙ MIXIN
# =========================================================

class HideSaveAndContinueMixin:
    def render_change_form(self, request, context, *args, **kwargs):
        context["show_save_and_continue"] = False
        return super().render_change_form(
            request, context, *args, **kwargs
        )

    def add_view(self, request, form_url="", extra_context=None):
        extra_context = {
            **(extra_context or {}),
            "title": getattr(
                self, "object_title", self.model._meta.verbose_name
            ),
        }
        return super().add_view(
            request, form_url, extra_context=extra_context
        )

    def change_view(
        self, request, object_id, form_url="", extra_context=None
    ):
        extra_context = {
            **(extra_context or {}),
            "title": getattr(
                self, "object_title", self.model._meta.verbose_name
            ),
        }
        return super().change_view(
            request, object_id, form_url, extra_context=extra_context
        )

    # def changelist_view(self, request, extra_context=None):
    #     # Правильная работа с QueryDict
    #     get_params = request.GET.copy()
    #     get_params["_facets"] = "True"
        
    #     extra_context = {
    #         **(extra_context or {}),
    #         "title": getattr(
    #             self,
    #             "list_title",
    #             self.model._meta.verbose_name_plural
    #         ),
    #     }
        
    #     return super().changelist_view(
    #         request,
    #         extra_context=extra_context
    #     )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Безопасная работа с super()
        try:
            field = super().formfield_for_foreignkey(
                db_field, request, **kwargs
            )
            
            if field and hasattr(field, "empty_label"):
                field.empty_label = "— выберите значение —"
                field.widget.attrs["data-placeholder"] = "— выберите значение —"
            
            return field
        except (AttributeError, TypeError):
            # Если у родителя нет этого метода
            return super().formfield_for_foreignkey(
                db_field, request, **kwargs
            )

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        try:
            field = super().formfield_for_manytomany(
                db_field, request, **kwargs
            )
            
            if field:
                field.widget.attrs["data-placeholder"] = "— выберите значения —"
            
            return field
        except (AttributeError, TypeError):
            return super().formfield_for_manytomany(
                db_field, request, **kwargs
            )


class AdminActionUXMixin:
    @admin.display(description="")
    def delete_link(self, obj):
        url = reverse(
            f"admin:{obj._meta.app_label}_{obj._meta.model_name}_delete",
            args=[obj.pk],
        )
        return format_html(
            '<a href="{}" class="delete-icon" title="Удалить" '
            'aria-label="Удалить">'
            '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" '
            'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M3 6h18"/><path d="M8 6V4h8v2"/>'
            '<path d="M19 6l-1 14H6L5 6"/>'
            '<path d="M10 11v5"/><path d="M14 11v5"/>'
            '</svg></a>',
            url,
        )

    class Media:
        css = {
            "all": ("main/admin/event.css",)
        }
        js = ("main/admin/actions.js",)

    
    def get_list_display(self, request):
        return tuple(
            field for field in super().get_list_display(request)
            if field != "edit_link"
        )

# =========================================================
# ИГРЫ
# =========================================================

class PlayerCountFilter(admin.SimpleListFilter):
    title = "Количество игроков"
    parameter_name = "player_count"

    def lookups(self, request, model_admin):
        return (
            ("2", "2 игрока"),
            ("3_4", "3–4 игрока"),
            ("5_plus", "5 и более игроков"),
        )

    def queryset(self, request, queryset):

        value = self.value()

        if value == "2":
            return queryset.filter(
                min_players__lte=2,
                max_players__gte=2,
            )

        if value == "3_4":
            return queryset.filter(
                min_players__lte=4,
                max_players__gte=3,
            )

        if value == "5_plus":
            return queryset.filter(
                max_players__gte=5,
            )

        return queryset


@admin.register(Game)
class GameAdmin(
    HideSaveAndContinueMixin,
    AdminActionUXMixin,
    admin.ModelAdmin,
):
    list_title = "Игры"
    object_title = "Игра"

    list_display = (
        "title",
        "min_players",
        "max_players",
        "delete_link",
    )

    list_display_links = (
        "title",
    )

    list_editable = (
        "min_players",
        "max_players",
    )

    list_filter = (
        PlayerCountFilter,
    )

    search_fields = (
        "title",
        "description",
    )

    ordering = (
        "title",
    )

    list_per_page = 25

    sortable_by = ()

    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    "title",
                    "description",
                    "image",
                )
            },
        ),
        (
            "Количество игроков",
            {
                "fields": (
                    "min_players",
                    "max_players",
                )
            },
        ),
    )


# =========================================================
# МЕРОПРИЯТИЯ
# =========================================================

class SeatsAvailabilityFilter(admin.SimpleListFilter):

    title = "Свободные места"
    parameter_name = "seats"

    def lookups(self, request, model_admin):
        return (
            (
                "available",
                "Есть свободные места",
            ),
            (
                "full",
                "Мест нет",
            ),
        )

    def queryset(self, request, queryset):

        if self.value() == "available":
            return queryset.filter(
                seats_left_count__gt=0
            )

        if self.value() == "full":
            return queryset.filter(
                seats_left_count__lte=0
            )

        return queryset


class EventDateFilter(admin.SimpleListFilter):

    title = "Дата мероприятия"
    parameter_name = "event_date"

    def lookups(self, request, model_admin):
        return (
            ("today", "Сегодня"),
            ("future", "Предстоящие"),
            ("past", "Прошедшие"),
        )

    def queryset(self, request, queryset):

        today = timezone.localdate()

        if self.value() == "today":
            return queryset.filter(
                date_time__date=today
            )

        if self.value() == "future":
            return queryset.filter(
                date_time__gt=timezone.now()
            )

        if self.value() == "past":
            return queryset.filter(
                date_time__lt=timezone.now()
            )

        return queryset


@admin.register(Event)
class EventAdmin(
    HideSaveAndContinueMixin,
    AdminActionUXMixin,
    admin.ModelAdmin,
):
    list_title = "Мероприятия"
    object_title = "Мероприятие"

    list_display = (
        "game",
        "host",
        "event_date",
        "max_seats",
        "seats_left",
        "delete_link",
    )

    list_display_links = (
        "game",
    )

    list_filter = (
        "game",
        "host",
        EventDateFilter,
        SeatsAvailabilityFilter,
    )

    search_fields = (
        "game__title",
        "host__username",
    )

    list_per_page = 20

    ordering = (
        "date_time",
    )

    list_select_related = (
        "game",
        "host",
    )

    sortable_by = ()

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        return queryset.annotate(
            registration_count=Count(
                "registrations"
            ),
            seats_left_count=(
                F("max_seats")
                - Count("registrations")
            ),
        )

    @admin.display(
        description="Дата и время",
    )
    def event_date(self, obj):

        local_time = timezone.localtime(
            obj.date_time
        )

        return local_time.strftime(
            "%d.%m.%Y %H:%M"
        )

    @admin.display(
        description="Свободных мест",
    )
    def seats_left(self, obj):

        return obj.seats_left_count

# =========================================================
# РЕГИСТРАЦИИ
# =========================================================

class RegistrationGameFilter(
    admin.SimpleListFilter
):

    title = "Игра"
    parameter_name = "game"

    def lookups(
        self,
        request,
        model_admin,
    ):

        games = (
            Game.objects
            .filter(
                events__registrations__isnull=False
            )
            .distinct()
            .order_by("title")
        )

        return (
            (str(game.pk), game.title)
            for game in games
        )

    def queryset(
        self,
        request,
        queryset,
    ):

        if self.value():

            return queryset.filter(
                event__game_id=self.value()
            )

        return queryset


class RegistrationAgeFilter(
    admin.SimpleListFilter
):

    title = "Возраст"
    parameter_name = "age_group"

    def lookups(
        self,
        request,
        model_admin,
    ):

        return (
            ("under18", "До 18 лет"),
            ("18_30", "18–30 лет"),
            ("31_50", "31–50 лет"),
            ("over50", "Старше 50 лет"),
        )

    def queryset(
        self,
        request,
        queryset,
    ):

        value = self.value()

        if value == "under18":
            return queryset.filter(
                age__lt=18
            )

        if value == "18_30":
            return queryset.filter(
                age__gte=18,
                age__lte=30,
            )

        if value == "31_50":
            return queryset.filter(
                age__gte=31,
                age__lte=50,
            )

        if value == "over50":
            return queryset.filter(
                age__gt=50
            )

        return queryset


@admin.register(Registration)
class RegistrationAdmin(
    HideSaveAndContinueMixin,
    AdminActionUXMixin,
    admin.ModelAdmin,
):
    list_title = "Регистрации"
    object_title = "Регистрация"


    list_display = (
        "full_name",
        "event",
        "user",
        "age",
        "phone",
        "created_at",
        "delete_link",
    )

    list_display_links = (
        "full_name",
    )

    list_filter = (
        RegistrationGameFilter,
        "event",
        RegistrationAgeFilter,
        (
            "created_at",
            admin.DateFieldListFilter,
        ),
    )

    search_fields = (
        "full_name",
        "phone",
        "user__username",
        "event__game__title",
    )

    readonly_fields = (
        "created_at",
    )

    list_per_page = 25

    ordering = (
        "-created_at",
    )

    list_select_related = (
        "event__game",
        "user",
    )

    sortable_by = ()


# =========================================================
# ПРАВИЛА
# =========================================================

@admin.register(Rule)
class RuleAdmin(
    HideSaveAndContinueMixin,
    AdminActionUXMixin,
    admin.ModelAdmin,
):
    list_title = "Правила"
    object_title = "Правила"


    list_display = (
        "title",
        "delete_link",
    )

    list_display_links = (
        "title",
    )

    search_fields = (
        "title",
        "description",
    )

    ordering = (
        "title",
    )

    list_per_page = 25

    sortable_by = ()


# =========================================================
# ПОЛЬЗОВАТЕЛИ
# =========================================================

class CustomUserAdmin(
    HideSaveAndContinueMixin,
    AdminActionUXMixin,
    UserAdmin,
):
    list_title = "Пользователи"

    list_display = (
        "username",
        "first_name",
        "last_name",
        "email",
        "is_staff",
        "is_active",
    )

    list_display_links = (
        "username",
    )

    list_filter = (
        "is_staff",
        "is_superuser",
        "is_active",
    )

    search_fields = (
        "username",
        "first_name",
        "last_name",
        "email",
    )

    ordering = (
        "username",
    )

    
    object_title = "Пользователь"

    fieldsets = (
        (
            "Учётная запись",
            {
                "fields": ("username",),
            },
        ),
        (
            "Личная информация",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "email",
                ),
            },
        ),
        (
            "Права доступа",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                ),
            },
        ),
        (
            "Дата регистрации",
            {
                "fields": ("date_joined",),
            },
        ),
    )

    readonly_fields = ("date_joined",)

    add_fieldsets = (
        (
            "Создание пользователя",
            {
                "classes": (
                    "wide",
                ),
                "fields": (
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    sortable_by = ()


# =========================================================
# ГРУППЫ
# =========================================================


# =========================================================
# ФОРМА ГРУППЫ
# =========================================================

class CustomGroupForm(GroupAdmin.form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["name"].label = "Название группы"
        self.fields["name"].help_text = (
            "Укажи понятное название, например: "
            "Администраторы, Модераторы или Редакторы."
        )

        self.fields["permissions"].label = "Права доступа"
        self.fields["permissions"].help_text = (
            "Выбери права, которые получат все участники группы. "
            "Слева доступны права, которые можно назначить, "
            "справа — уже выбранные права. "
            "Для переноса используй стрелки между списками."
        )

        # Делаем названия разрешений понятнее
        self.fields["permissions"].label_from_instance = (
            self.permission_label
        )

        allowed_models = {
            "game",
            "event",
            "registration",
            "rule",
            "user",
            "group",
        }

        self.fields["permissions"].queryset = (
            self.fields["permissions"].queryset.filter(
                content_type__app_label="main",
                content_type__model__in=allowed_models,
            )
            | self.fields["permissions"].queryset.filter(
                content_type__app_label="auth",
                content_type__model__in={"user", "group"},
            )
        ).distinct()

    @staticmethod
    def permission_label(permission):
        actions = {
            "view": "Просмотр",
            "add": "Создание",
            "change": "Изменение",
            "delete": "Удаление",
        }

        models = {
            "game": "Игры",
            "event": "Мероприятия",
            "registration": "Регистрации",
            "rule": "Правила",
            "user": "Пользователи",
            "group": "Группы",
        }

        descriptions = {
            "view": "Просмотр информации",
            "add": "Создание новых записей",
            "change": "Редактирование записей",
            "delete": "Удаление записей",
        }

        codename = permission.codename

        for action, action_title in actions.items():
            prefix = f"{action}_"

            if codename.startswith(prefix):
                model_name = codename[len(prefix):]
                model_title = models.get(model_name)

                # Не показываем технические модели Django
                if model_title is None:
                    return None

                return (
                    f"{action_title} — {model_title} "
                    f"({descriptions[action]})"
                )

        return None



# =========================================================
# АДМИНКА ГРУПП
# =========================================================

class CustomGroupAdmin(
    HideSaveAndContinueMixin,
    AdminActionUXMixin,
    GroupAdmin,
):
    form = CustomGroupForm

    list_title = "Группы"
    object_title = "Группа"

    
    readonly_fields = ("users_in_group",)

    fieldsets = (
        (
            "Основная информация",
            {
                "fields": ("name",),
            },
        ),
        (
            "Участники группы",
            {
                "fields": ("users_in_group",),
            },
        ),
        (
            "Настройка доступа",
            {
                "description": (
                    "Разрешения будут действовать для всех "
                    "пользователей этой группы."
                ),
                "fields": ("permissions",),
            },
        ),
    )

    @admin.display(description="Пользователи группы")
    def users_in_group(self, obj):
        users = obj.user_set.all().order_by("username")

        if not users.exists():
            return "В группе пока нет пользователей."

        return format_html_join(
            "",
            '<div style="margin-bottom: 6px;">'
            '<a href="{}">{}</a></div>',
            (
                (
                    reverse("admin:auth_user_change", args=(user.pk,)),
                    user.username,
                )
                for user in users
            ),
        )


    filter_horizontal = ("permissions",)

    list_display = (
        "name",
        "user_count",
    )

    list_display_links = ("name",)
    search_fields = ("name",)
    ordering = ("name",)
    sortable_by = ()

    @admin.display(description="Пользователей")
    def user_count(self, obj):
        return obj.user_set.count()



# Убираем стандартные регистрации Django
admin.site.unregister(User)
admin.site.unregister(Group)

# Регистрируем свои варианты
admin.site.register(
    User,
    CustomUserAdmin,
)

admin.site.register(
    Group,
    CustomGroupAdmin,
)
