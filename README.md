# SpaceBoard (BoardSpace)

Board game club website: event schedule, game library, player-created games,
1-click registration, a custom admin panel, and mini-games.

## Tech Stack

- Python 3.14, Django 5.x/6.x, SQLite
- No third-party Django packages (only Django + Pillow for images)

## Quick Start

On Windows the easiest way is to double-click `start.bat` — it installs the
dependencies, applies migrations and opens the site in the browser.

Manual start:

```powershell
pip install django pillow
python manage.py migrate
python manage.py seed_demo          # demo data: games, tables, events, rules, hosts
python manage.py refresh_schedule   # move past demo events to the coming weeks
python manage.py runserver
```

Website: http://127.0.0.1:8000/
Custom admin panel: http://127.0.0.1:8000/panel/ — username `Admin1`, password `12345678`
Django admin (advanced): http://127.0.0.1:8000/admin/

Demo player accounts (password `demo12345`): `igor`, `anya`, `dima` (game hosts).

## Implemented Features

- **Database**: games (genre, difficulty, min/max duration, price, age rating, cover),
  tables (fixed list with capacity), events (club/player origin, host request, visibility,
  status incl. moderation), registrations (confirmation, payer, invited friends),
  club rules, user profiles, and Snake game scores.
- **Event Schedule**: upcoming public events, filters (all/today/tomorrow/weekend),
  game description modal with price and duration, club/player badges, empty state.
- **Game Library**: cards with genre filters, price, duration range, and a description modal.
- **Sign Up & Login**: registration by phone with an SMS demo code; login by phone or email;
  email is optional and can be added later in the profile.
- **Player-created games** (`/my-games/new/`): a player picks a game, date, time and free table,
  chooses a host (specific / none / let the club decide), opens the game to everyone or keeps it
  private, and pre-registers friends by phone. Requests go to moderation; games can be created
  at least 3 days ahead. Private games are hidden from the schedule.
- **Event Registration**: 1-click registration for authenticated users, guest form for visitors,
  seat limits, duplicate prevention, phone-based linking of guest records to accounts.
  Registrations are confirmed in the profile; moderators get a call list for unconfirmed guests
  1 day before an open game. Cancelling frees the seat.
- **Payments**: invited friends are paid for by the organizer, self-registered players pay
  themselves; the panel shows the amount due from organizers (cash at the club).
- **Custom admin panel** (`/panel/`, staff only): dashboard, game and event CRUD, moderation
  of player requests with host assignment, registrations, call list, payments, rules,
  tables and hosts. Django admin remains available for advanced operations.
- **Profile** (`/profile/`): upcoming registrations with confirmation/cancellation, game history,
  created games and their moderation status, profile editing (optional email).
- **Mini-Games** (`/snake/`): 20x20 canvas Snake with dice food, animations, pause,
  swipe controls, and a top-10 leaderboard saved to the database.
- **Demo data**: `python manage.py seed_demo` (safe to run repeatedly) and
  `python manage.py refresh_schedule` to keep the schedule in the future.

## Tests

```powershell
python manage.py test main
```

39 tests cover models, auth, booking, phone linking, player games, moderation,
privacy, tables, and panel access.

## Future Ideas

- Sponsor "golden die" in Snake instead of intrusive ads.
- Seasonal Snake leaderboard resets and weekly rewards.
- Multiplayer games (charades, crocodile) as a separate section.
- Online payments and SMS notifications.

## Project Structure

```text
BoardSpace/   Django settings
main/         app: models, views, urls, forms, admin, services, panel_views
  templates/main/    public pages (base.html + child templates)
  templates/panel/   custom admin panel
  static/main/       css, js, images
  management/commands/seed_demo.py, refresh_schedule.py
media/        uploaded game cover images
```
