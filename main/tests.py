from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Game, Event, Registration, Rule, SnakeScore, Table, normalize_phone


def make_user(username='player', phone=None):
    if phone is None:
        tail = f"{abs(hash(username)) % 10**9:09d}"
        phone = f'+375 (29) {tail[:3]}-{tail[3:5]}-{tail[5:7]}'
    user = User.objects.create_user(username=username, email=f'{username}@example.com',
                                    password='secret123', first_name='Игрок')
    user.profile.phone = phone
    user.profile.save()
    return user


def make_game(title='Мафия', min_players=6, max_players=20):
    return Game.objects.create(
        title=title, description='Тестовая игра',
        min_players=min_players, max_players=max_players, genre='party',
    )


def make_event(game=None, max_seats=5, days_ahead=3):
    host = User.objects.create_user(username='host', password='secret123')
    return Event.objects.create(
        game=game or make_game(),
        host=host,
        date_time=timezone.now() + timedelta(days=days_ahead),
        max_seats=max_seats,
        location='Клуб',
    )


class ModelTests(TestCase):
    def test_game_image_url_fallback(self):
        game = make_game()
        self.assertIn('game_placeholder', game.image_url)

    def test_seats_left_counts_active_only(self):
        event = make_event(max_seats=3)
        guest = make_user()
        Registration.objects.create(event=event, user=guest, full_name='Г', phone='+375 (29) 111-11-11')
        self.assertEqual(event.seats_left(), 2)
        Registration.objects.create(event=event, full_name='Гость2', phone='+375 (29) 222-22-22')
        self.assertEqual(event.seats_left(), 1)
        # отменённая запись не занимает место
        reg = Registration.objects.create(event=event, full_name='Гость3', phone='+375 (29) 333-33-33')
        reg.status = 'cancelled'
        reg.save()
        self.assertEqual(event.seats_left(), 1)

    def test_rule_points_list(self):
        rule = Rule.objects.create(title='Т', description='Д', points='один\nдва\n\n три ')
        self.assertEqual(rule.points_list, ['один', 'два', 'три'])


class PageTests(TestCase):
    def setUp(self):
        self.event = make_event()

    def test_index_contains_event(self):
        resp = self.client.get(reverse('index'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.event.game.title)

    def test_library_contains_games(self):
        resp = self.client.get(reverse('library'))
        self.assertContains(resp, self.event.game.title)

    def test_rules_page(self):
        Rule.objects.create(title='Пунктуальность', description='Приходите вовремя',
                            points='пункт 1', category='booking')
        resp = self.client.get(reverse('rules'))
        self.assertContains(resp, 'Пунктуальность')

    def test_profile_requires_login(self):
        resp = self.client.get(reverse('profile'))
        self.assertEqual(resp.status_code, 302)


class AuthTests(TestCase):
    def test_register_login_logout_flow(self):
        phone = '+375 (29) 555-66-77'
        resp = self.client.post(reverse('send_code'), {'phone': phone})
        data = resp.json()
        self.assertTrue(data['ok'])
        code = data['demo_code']

        resp = self.client.post(reverse('register'), {
            'name': 'Новый Игрок', 'phone': phone,
            'code': code, 'password': 'secret123', 'password2': 'secret123',
        })
        self.assertTrue(resp.json()['ok'])
        user = User.objects.get(username='+375295556677')
        self.assertEqual(user.profile.phone, phone)

        # повторная регистрация на тот же телефон отклоняется
        resp = self.client.post(reverse('send_code'), {'phone': phone})
        self.assertFalse(resp.json()['ok'])

        self.client.post(reverse('logout'))
        resp = self.client.post(reverse('login'), {'phone': phone, 'password': 'secret123'})
        self.assertTrue(resp.json()['ok'])

        # вход по email тоже работает, если email указан в профиле
        user.email = 'new@example.com'
        user.save()
        self.client.post(reverse('logout'))
        resp = self.client.post(reverse('login'), {'email': 'new@example.com', 'password': 'secret123'})
        self.assertTrue(resp.json()['ok'])

    def test_register_wrong_code_rejected(self):
        phone = '+375 (29) 888-99-00'
        self.client.post(reverse('send_code'), {'phone': phone})
        resp = self.client.post(reverse('register'), {
            'name': 'Ктото', 'phone': phone,
            'code': '0000', 'password': 'secret123', 'password2': 'secret123',
        })
        self.assertFalse(resp.json()['ok'])

    def test_register_password_mismatch(self):
        phone = '+375 (29) 121-31-41'
        code = self.client.post(reverse('send_code'), {'phone': phone}).json()['demo_code']
        resp = self.client.post(reverse('register'), {
            'name': 'Ктото', 'phone': phone,
            'code': code, 'password': 'secret123', 'password2': 'другойпароль',
        })
        self.assertFalse(resp.json()['ok'])


class SnakePageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='gamer', password='secret123')

    def test_snake_page_renders(self):
        resp = self.client.get(reverse('snake'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'id="snake-canvas"')
        self.assertContains(resp, 'snake_js.js')

    def test_snake_in_navigation(self):
        resp = self.client.get(reverse('index'))
        self.assertContains(resp, 'href="/snake/"')
        self.assertContains(resp, 'Мини-игры')

    def test_snake_static_exists(self):
        from django.contrib.staticfiles import finders
        self.assertIsNotNone(finders.find('main/js/snake_js.js'))
        self.assertIsNotNone(finders.find('main/css/style_snake.css'))

    def test_score_requires_login(self):
        resp = self.client.post(reverse('snake_score'), {'score': 5})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(SnakeScore.objects.count(), 0)

    def test_score_saved_and_ranked(self):
        self.client.login(username='gamer', password='secret123')
        resp = self.client.post(reverse('snake_score'), {'length': 10, 'points': 22})
        data = resp.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['position'], 1)
        self.assertEqual(SnakeScore.objects.filter(user=self.user).count(), 1)

        # второй игрок с большей длиной — выше в топе
        User.objects.create_user(username='champ', password='secret123')
        c2 = Client()
        c2.login(username='champ', password='secret123')
        data2 = c2.post(reverse('snake_score'), {'length': 14, 'points': 5}).json()
        self.assertEqual(data2['position'], 1)
        self.assertEqual(len(data2['leaders']), 2)
        self.assertEqual(data2['leaders'][0]['length'], 14)

    def test_rank_tiebreak_by_points(self):
        # при равной длине выше тот, у кого больше очков
        u1 = User.objects.create_user(username='a1', password='secret123')
        u2 = User.objects.create_user(username='b2', password='secret123')
        SnakeScore.objects.create(user=u1, length=10, points=30)
        SnakeScore.objects.create(user=u2, length=10, points=45)
        top = SnakeScore.leaders()
        self.assertEqual(top[0]['name'], 'b2')
        self.assertEqual(top[1]['name'], 'a1')

    def test_best_party_per_user(self):
        # у игрока учитывается лучшая партия: длина, затем очки
        SnakeScore.objects.create(user=self.user, length=8, points=50)
        SnakeScore.objects.create(user=self.user, length=12, points=10)
        SnakeScore.objects.create(user=self.user, length=8, points=60)
        top = SnakeScore.leaders()
        self.assertEqual(len(top), 1)
        self.assertEqual(top[0]['length'], 12)

    def test_score_validation(self):
        self.client.login(username='gamer', password='secret123')
        for bad in ({'length': 'abc', 'points': 1}, {'length': -1, 'points': 1},
                    {'length': 5, 'points': 'x'}, {}):
            resp = self.client.post(reverse('snake_score'), bad)
            self.assertEqual(resp.status_code, 400)
        self.assertEqual(SnakeScore.objects.count(), 0)

    def test_leaders_page_shows_top(self):
        SnakeScore.objects.create(user=self.user, length=7, points=30)
        resp = self.client.get(reverse('snake'))
        self.assertContains(resp, 'gamer')
        self.assertContains(resp, '30')


class BookingTests(TestCase):
    def setUp(self):
        self.event = make_event(max_seats=2)
        self.user = make_user()
        self.client.login(username='player', password='secret123')

    def test_one_click_booking(self):
        resp = self.client.post(reverse('booking'), {'event_id': self.event.id})
        data = resp.json()
        self.assertTrue(data['ok'])
        self.assertTrue(Registration.objects.filter(event=self.event, user=self.user).exists())

    def test_duplicate_rejected(self):
        self.client.post(reverse('booking'), {'event_id': self.event.id})
        resp = self.client.post(reverse('booking'), {'event_id': self.event.id})
        self.assertFalse(resp.json()['ok'])

    def test_guest_booking_and_seats_limit(self):
        self.client.post(reverse('booking'), {'event_id': self.event.id})
        self.client.post(reverse('logout'))
        c = self.client
        resp = c.post(reverse('booking'), {
            'event_id': self.event.id, 'full_name': 'Гость',
            'phone': '+375 (29) 343-53-53', 'email': 'g@example.com',
        })
        self.assertTrue(resp.json()['ok'])
        # мест больше нет
        resp = c.post(reverse('booking'), {
            'event_id': self.event.id, 'full_name': 'Гость 2',
            'phone': '+375 (29) 454-64-64', 'email': 'g2@example.com',
        })
        self.assertFalse(resp.json()['ok'])
        self.assertIn('мест', resp.json()['error'])

    def test_cancel_own_booking(self):
        self.client.post(reverse('booking'), {'event_id': self.event.id})
        reg = Registration.objects.get(event=self.event, user=self.user)
        resp = self.client.post(reverse('cancel_booking', args=[reg.id]))
        self.assertEqual(resp.status_code, 302)
        reg.refresh_from_db()
        self.assertEqual(reg.status, 'cancelled')

    def test_cannot_cancel_foreign_booking(self):
        other = make_user(username='other')
        reg = Registration.objects.create(event=self.event, user=other,
                                          full_name='Другой', phone='+375 (29) 565-75-75')
        resp = self.client.post(reverse('cancel_booking', args=[reg.id]))
        self.assertEqual(resp.status_code, 404)

    def test_past_event_rejected(self):
        self.event.date_time = timezone.now() - timedelta(days=1)
        self.event.save()
        resp = self.client.post(reverse('booking'), {'event_id': self.event.id})
        self.assertFalse(resp.json()['ok'])


class GameDataTests(TestCase):
    def test_price_and_duration_labels(self):
        game = make_game('Тестовая игра', 2, 4)
        game.duration_min = 30
        game.duration_max = 60
        game.price = 15
        game.save()
        self.assertEqual(game.duration_label, '30–60 мин')
        self.assertEqual(game.price_label, '15 BYN')

    def test_free_game_label(self):
        game = make_game('Бесплатная', 2, 4)
        self.assertEqual(game.price_label, 'Бесплатно')


class PlayerGameTests(TestCase):
    def setUp(self):
        self.user = make_user('creator', '+375 (29) 700-00-01')
        self.game = make_game('Каркасон', 2, 5)
        self.game.duration_min = 45
        self.game.duration_max = 60
        self.game.save()
        self.table = Table.objects.get_or_create(name='Стол 1', defaults={'seats': 6})[0]
        self.client.force_login(self.user)

    def payload(self, **kwargs):
        start = timezone.localtime() + timedelta(days=5)
        data = {
            'game': self.game.id,
            'date': start.date().isoformat(),
            'time': '18:00',
            'table': self.table.id,
            'max_seats': 4,
            'host_mode': 'none',
            'is_public': 'on',
            'friends': '',
        }
        data.update(kwargs)
        return data

    def test_requires_login(self):
        self.client.post(reverse('logout'))
        resp = self.client.get(reverse('player_game_create'))
        self.assertEqual(resp.status_code, 302)

    def test_creates_pending_player_event(self):
        resp = self.client.post(reverse('player_game_create'), self.payload())
        self.assertEqual(resp.status_code, 302)
        event = Event.objects.get(created_by=self.user)
        self.assertEqual(event.status, 'pending')
        self.assertEqual(event.origin, 'player')
        self.assertEqual(event.table, self.table)
        self.assertTrue(
            Registration.objects.filter(event=event, user=self.user).exists()
        )

    def test_friend_with_account_gets_registration(self):
        friend = make_user('friend', '+375 (29) 700-00-02')
        resp = self.client.post(reverse('player_game_create'), self.payload(
            friends='Друг, +375 (29) 700-00-02',
        ))
        self.assertEqual(resp.status_code, 302)
        event = Event.objects.get(created_by=self.user)
        reg = Registration.objects.get(event=event, user=friend)
        self.assertEqual(reg.paid_by, 'host')
        self.assertEqual(reg.invited_by, self.user)

    def test_guest_friend_stored_by_phone(self):
        self.client.post(reverse('player_game_create'), self.payload(
            friends='Гость, +375 (29) 700-00-03',
        ))
        event = Event.objects.get(created_by=self.user)
        reg = Registration.objects.get(event=event, phone_key=normalize_phone('+375 (29) 700-00-03'))
        self.assertIsNone(reg.user)
        self.assertEqual(reg.paid_by, 'host')

    def test_table_conflict_rejected(self):
        self.client.post(reverse('player_game_create'), self.payload())
        resp = self.client.post(reverse('player_game_create'), self.payload())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Event.objects.filter(created_by=self.user).count(), 1)
        self.assertContains(resp, 'занят')

    def test_availability_endpoint(self):
        start = timezone.localtime() + timedelta(days=5)
        resp = self.client.get(reverse('game_availability'), {
            'game': self.game.id,
            'date': start.date().isoformat(),
            'time': '18:00',
        })
        data = resp.json()
        self.assertTrue(data['ok'])
        self.assertIn(self.table.id, [t['id'] for t in data['tables']])

    def test_private_event_hidden_and_not_bookable(self):
        event = Event.objects.create(
            game=self.game, host=None, created_by=self.user,
            date_time=timezone.now() + timedelta(days=5),
            duration_min=45, max_seats=4, table=self.table,
            origin='player', is_public=False, status='planned',
        )
        self.client.post(reverse('logout'))
        resp = self.client.get(reverse('index'))
        self.assertNotIn(event, list(resp.context['events']))
        resp = self.client.post(reverse('booking'), {'event_id': event.id})
        self.assertEqual(resp.status_code, 400)
        self.assertIn('приглаш', resp.json()['error'])


class ConfirmationTests(TestCase):
    def setUp(self):
        self.user = make_user('confirm', '+375 (29) 700-00-10')
        self.event = make_event(days_ahead=4)
        self.reg = Registration.objects.create(
            event=self.event, user=self.user,
            full_name='Тест', phone='+375 (29) 700-00-10',
        )
        self.client.force_login(self.user)

    def test_confirm_booking(self):
        resp = self.client.post(reverse('confirm_booking', args=[self.reg.id]))
        self.assertEqual(resp.status_code, 302)
        self.reg.refresh_from_db()
        self.assertTrue(self.reg.is_confirmed)
        self.assertIsNotNone(self.reg.confirmed_at)

    def test_guest_registration_links_after_signup(self):
        phone = '+375 (29) 700-00-11'
        Registration.objects.create(
            event=self.event, user=None, full_name='Гость', phone=phone,
        )
        self.client.post(reverse('logout'))
        code = self.client.post(reverse('send_code'), {'phone': phone}).json()['demo_code']
        resp = self.client.post(reverse('register'), {
            'name': 'Новый', 'phone': phone, 'code': code,
            'password': 'secret123', 'password2': 'secret123',
        })
        self.assertTrue(resp.json()['ok'])
        reg = Registration.objects.get(event=self.event, phone_key=normalize_phone(phone))
        self.assertIsNotNone(reg.user)


class PanelTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username='staff', password='secret123', is_staff=True,
        )
        self.player = make_user('plain')

    def test_staff_can_open_panel(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('panel_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('panel_requests')).status_code, 200)

    def test_non_staff_forbidden(self):
        self.client.force_login(self.player)
        self.assertEqual(self.client.get(reverse('panel_dashboard')).status_code, 403)

    def test_moderation_publishes_request(self):
        game = make_game('Заявка')
        table = Table.objects.get_or_create(name='Стол 3', defaults={'seats': 6})[0]
        event = Event.objects.create(
            game=game, created_by=self.player, host=None,
            date_time=timezone.now() + timedelta(days=5),
            duration_min=60, max_seats=4, table=table,
            origin='player', status='pending',
        )
        self.client.force_login(self.staff)
        resp = self.client.post(reverse('panel_request_detail', args=[event.id]), {
            'action': 'approve', 'host': '',
        })
        self.assertEqual(resp.status_code, 302)
        event.refresh_from_db()
        self.assertEqual(event.status, 'planned')
        self.assertIsNone(event.host)


