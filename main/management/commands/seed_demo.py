import shutil
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from main.models import Game, Event, Registration, Rule, Table

STATIC_IMG = Path(__file__).resolve().parents[2] / 'static' / 'main' / 'img'
LOCATION = 'Клуб BoardSpace, ул. Советская, 15'

GAMES = [
    dict(title='Покорение Марса', img='mr.jpg', genre='strategy', difficulty='medium',
         min_players=1, max_players=5, duration_min=120, age_limit='12+',
         description='Стратегия терраформирования Красной планеты. Каждый игрок возглавляет корпорацию, '
                     'развивает инфраструктуру и вкладывает ресурсы в общие проекты: повышение температуры, '
                     'создание океанов, строительство городов и озеленение поверхности.'),
    dict(title='Каркасон', img='Kr.avif', genre='family', difficulty='easy',
         min_players=2, max_players=5, duration_min=45, age_limit='8+',
         description='Классическая игра про выкладывание тайлов. Игроки строят города, дороги и монастыри, '
                     'размещая фигурки на карте и захватывая территории.'),
    dict(title='7 Wonders', img='7.jpg', genre='strategy', difficulty='easy',
         min_players=2, max_players=7, duration_min=30, age_limit='10+',
         description='Карточная стратегия про развитие древних цивилизаций. Игроки строят чудеса света, '
                     'развивают науку, торговлю и армию, соревнуясь за победу.'),
    dict(title='Колонизаторы', img='Kol.png', genre='strategy', difficulty='medium',
         min_players=3, max_players=4, duration_min=120, age_limit='10+',
         description='Легендарная игра про освоение острова Катан. Игроки добывают ресурсы, строят города '
                     'и дороги, торгуют друг с другом и борются за лучшие земли.'),
    dict(title='Мафия', img='mf.jpg', genre='party', difficulty='easy',
         min_players=6, max_players=20, duration_min=30, age_limit='12+',
         description='Командная игра на общение и логику. Мирные жители пытаются вычислить мафию, '
                     'а мафия — устранить всех мирных, не раскрыв себя.'),
    dict(title='D&D: Проклятие Страда', img='pr.jpg', genre='rpg', difficulty='hard',
         min_players=3, max_players=5, duration_min=180, age_limit='16+',
         description='Готическое приключение в мире Равенлофта. Игроки исследуют мрачный замок Страда '
                     'фон Заровича, сражаются с монстрами и разгадывают тёмные тайны.'),
    dict(title='Дикоросы', img='d.webp', genre='family', difficulty='easy',
         min_players=1, max_players=5, duration_min=45, age_limit='8+',
         description='Уютная игра про сбор грибов и трав. Игроки гуляют по лесу, собирают дикоросы, '
                     'готовят из них блюда и выполняют заказы.'),
    dict(title='Кодовые имена', img='cod.jpg', genre='party', difficulty='easy',
         min_players=4, max_players=10, duration_min=15, age_limit='12+',
         description='Командная игра на ассоциации. Капитан даёт подсказки из одного слова, а команда '
                     'угадывает слова на поле, стараясь не попасть на чужие.'),
]

PRICES = {
    'Покорение Марса': ('20.00', 180),
    'Каркасон': ('10.00', 45),
    '7 Wonders': ('10.00', 45),
    'Колонизаторы': ('15.00', 120),
    'Мафия': ('10.00', 60),
    'D&D: Проклятие Страда': ('25.00', 240),
    'Дикоросы': ('10.00', 45),
    'Кодовые имена': ('10.00', 30),
}

RULES = [
    dict(title='Общие положения', category='general', icon='main/img/users_a.png',
         points=['Атмосфера дружелюбия и комфорта для каждого игрока.',
                 'Все участники обязаны соблюдать правила клуба.',
                 'Администрация всегда готова помочь с правилами.'],
         description='В нашем клубе мы создаём атмосферу дружелюбия и комфорта для каждого игрока. '
                     'Все участники обязаны соблюдать правила клуба — это основа уважения друг к другу. '
                     'Администрация всегда готова помочь разобраться в правилах и подсказать, как лучше провести время.'),
    dict(title='Поведение за столом', category='behavior', icon='main/img/user_d.png',
         points=['Уважайте ход мысли соперников и не торопите их.',
                 'Полный запрет на токсичность и оскорбления.',
                 'Старайтесь не отвлекаться на телефон во время партии.'],
         description='За столом важно уважать ход мысли соперников и не торопить их — каждый имеет право подумать. '
                     'Токсичность и оскорбления строго запрещены. Старайтесь не отвлекаться на телефон во время '
                     'партии, чтобы не мешать другим игрокам и не терять нить игры.'),
    dict(title='Бережное отношение', category='general', icon='main/img/dice_a.png',
         points=['Еда и напитки — строго отдельно от компонентов.',
                 'Аккуратно перемешивайте карты и берегите протекторы.',
                 'Сообщайте игроведу, если деталь или карта повреждена.'],
         description='Еда и напитки должны находиться строго отдельно от игровых компонентов — это поможет '
                     'сохранить игры в хорошем состоянии. Аккуратно перемешивайте карты и берегите протекторы. '
                     'Если вы заметили, что деталь или карта повреждена, обязательно сообщите игроведу.'),
    dict(title='Запись и отмена', category='booking', icon='main/img/clock_d.png',
         points=['Записывайтесь на игротеки заранее через сайт.',
                 'Отмена записи минимум за 2 часа до начала партии.',
                 'Предупреждайте в чате, если опаздываете.'],
         description='Записывайтесь на игротеки заранее через сайт — так мы сможем подготовить нужное '
                     'количество мест и ведущих. Если планы изменились, отмените запись минимум за 2 часа '
                     'до начала партии. Если опаздываете — предупредите в чате, чтобы вас дождались.'),
    dict(title='Опоздания', category='booking', icon='main/img/clock_d.png',
         points=['Приходите за 10 минут до начала игротеки.',
                 'Если опаздываете — предупредите ведущего.',
                 'Опоздание более 20 минут — место может быть отдано другому.'],
         description='Лучше приходить за 10 минут до начала игротеки — так вы успеете освоиться и познакомиться '
                     'с другими игроками. Если опаздываете — предупредите ведущего. При опоздании более 20 минут '
                     'ваше место может быть отдано другому игроку, ожидающему в резерве.'),
    dict(title='Игротеки для новичков', category='games', icon='main/img/dice_a.png',
         points=['Каждую неделю — специальные встречи для новых игроков.',
                 'Ведущий поможет разобраться в правилах.',
                 'Не нужно знать игры заранее — всему научим.'],
         description='Каждую неделю мы проводим специальные встречи для тех, кто только начинает знакомиться '
                     'с настольными играми. Ведущий поможет разобраться в правилах и подскажет, с какой игры '
                     'лучше начать. Вам не нужно знать игры заранее — всему научим на месте.'),
    dict(title='Тематические игротеки', category='games', icon='main/img/trophy_a.png',
         points=['Раз в месяц — игротеки по определённой игре.',
                 'Анонсы в разделе «Афиша».',
                 'Запись обязательна — количество мест ограничено.'],
         description='Раз в месяц мы проводим тематические игротеки, посвящённые определённой игре или жанру. '
                     'Анонсы публикуются в разделе «Афиша». Запись на такие встречи обязательна — количество '
                     'мест ограничено, и они быстро заполняются.'),
    dict(title='Уважение к ведущим', category='behavior', icon='main/img/user_d.png',
         points=['Ведущий — главный за столом во время партии.',
                 'Спорные моменты решает ведущий.',
                 'Не спорьте с ведущим во время игры — обсудите после.'],
         description='Ведущий — главный за столом во время партии. Все спорные моменты решает именно он, '
                     'опираясь на правила. Не спорьте с ведущим во время игры — это мешает процессу. '
                     'Если остались вопросы, обсудите их после партии в спокойной обстановке.'),
]

HOSTS = [
    dict(username='igor', first_name='Игорь', last_name=''),
    dict(username='anya', first_name='Аня', last_name=''),
    dict(username='dima', first_name='Дима', last_name=''),
]


class Command(BaseCommand):
    help = 'Наполняет БД демо-данными: игры, мероприятия, правила, ведущие'

    def handle(self, *args, **options):
        # 1. Ведущие
        hosts = {}
        for h in HOSTS:
            email = f"{h['username']}@demo.by"
            user, created = User.objects.get_or_create(
                username=h['username'],
                defaults=dict(
                    first_name=h['first_name'],
                    last_name=h['last_name'],
                    email=email,
                ),
            )
            if created:
                user.set_password('demo12345')
                user.save()
            elif not user.email:
                user.email = email
                user.save()
            hosts[h['first_name']] = user
        self.stdout.write(f"Ведущие: {len(hosts)}")

        # 2. Игры (+ копия картинок в media/games/)
        games = {}
        for g in GAMES:
            defaults = {k: v for k, v in g.items() if k != 'img'}
            price, duration_max = PRICES.get(g['title'], ('0.00', None))
            defaults['price'] = price
            defaults['duration_max'] = duration_max
            game, _ = Game.objects.update_or_create(
                title=g['title'],
                defaults=defaults,
            )
            if not game.image:
                src = STATIC_IMG / g['img']
                if src.exists():
                    with src.open('rb') as f:
                        game.image.save(g['img'], File(f), save=True)
            games[g['title']] = game
        self.stdout.write(f"Игры: {Game.objects.count()}")

        # 3. Мероприятия на ближайшие 10 дней
        if Event.objects.count() == 0:
            now = timezone.localtime()
            schedule = [
                ('D&D: Проклятие Страда', 'Игорь', 1, 18, 6, 'game_night', 'Стол «Равенлофт»'),
                ('Мафия', 'Аня', 1, 19, 8, 'game_night', 'Большой зал'),
                ('Покорение Марса', 'Дима', 2, 15, 4, 'game_night', 'Стол «Марс»'),
                ('Каркасон', 'Аня', 3, 17, 5, 'game_night', ''),
                ('Кодовые имена', 'Дима', 4, 19, 10, 'game_night', 'Большой зал'),
                ('Колонизаторы', 'Дима', 5, 17, 4, 'tournament', 'Турнирный стол'),
                ('Мафия', 'Аня', 6, 19, 8, 'game_night', 'Большой зал'),
                ('7 Wonders', 'Игорь', 6, 18, 7, 'tournament', 'Турнирный стол'),
                ('Дикоросы', 'Аня', 8, 16, 5, 'meetup', 'Уголок у окна'),
                ('D&D: Проклятие Страда', 'Игорь', 10, 18, 6, 'game_night', 'Стол «Равенлофт»'),
            ]
            for title, host, day_offset, hour, seats, etype, table in schedule:
                dt = (now + timezone.timedelta(days=day_offset)).replace(
                    hour=hour, minute=0, second=0, microsecond=0)
                game = games[title]
                Event.objects.create(
                    game=game,
                    host=hosts[host],
                    date_time=dt,
                    duration_min=game.duration_for_slot,
                    max_seats=seats,
                    table=Table.objects.filter(name=table).first(),
                    table_info=table,
                    event_type=etype,
                    origin='club',
                    is_public=True,
                    location=LOCATION,
                    status='planned',
                )
            self.stdout.write(f"Мероприятия: {Event.objects.count()}")
        else:
            self.stdout.write("Мероприятия уже есть — пропускаю")

        # 4. Правила
        for r in RULES:
            Rule.objects.update_or_create(
                title=r['title'],
                defaults=dict(
                    description=r['description'],
                    points='\n'.join(r['points']),
                    category=r['category'],
                    icon=r['icon'],
                ),
            )
        self.stdout.write(f"Правила: {Rule.objects.count()}")

        self.stdout.write(self.style.SUCCESS('Демо-данные загружены.'))
