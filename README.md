# SpaceBoard (BoardSpace)

Board game club website: event schedule, game library, 1-click event registration, and mini-games.

## Tech Stack

- Python 3.14, Django 5.x, SQLite
- No third-party Django packages (only Django + Pillow for images)

## Quick Start

```powershell
pip install django pillow
python manage.py migrate
python manage.py seed_demo      # demo data: games, events, rules, game masters
python manage.py runserver
```

Website: http://127.0.0.1:8000/  
Admin panel: http://127.0.0.1:8000/admin/ — username `Admin1`, password `12345678`

Demo player accounts (password `demo12345`): `igor`, `anya`, `dima` (game masters).

## Implemented Features

- **Database**: games (genre, difficulty, duration, age rating, cover image),
  events (game night/tournament/offline meetup, status, location, table),
  registrations (authenticated users + guests, statuses: registered/attended/no-show/canceled),
  club rules, user profiles, and Snake game scores.
- **Event Schedule**: events loaded from the DB, filters (all/today/tomorrow/weekend), and an "all events" modal.
- **Game Library**: game cards from the DB, genre filters, and a description modal.
- **Sign Up & Login**: email + phone (SMS code is a demo stub displayed on screen)
  and password. Modals available on all pages.
- **Event Registration**: 1-click registration from the event card for authenticated users;
  form for guests (name, phone, email, comment). Includes seat limit checks, duplicate prevention, and past event validation.
- **User Profile** (`/profile/`): upcoming registrations with cancellation + game history.
- **Mini-Games** (`/snake/`, "Snake" game): 20x20 canvas, dice as food,
  smooth animations (movement interpolation, dice pop, eating ring effect),
  3-move input buffer, pause (`P` + auto-pause), swipe controls, high score in `localStorage`.
  Scroll-free layout: leaderboard on the left, game board in the center, score on the right;
  on mobile devices, the leaderboard is placed in a slide-out drawer. For authenticated users, scores are saved to the DB
  (`SnakeScore`) and appear in the club's top 10 (player's best score);
  guests see a prompt to log in.
- **Admin Panel**: inline registrations inside events, filters, search, bulk actions
  ("attended" / "no-show"), date hierarchy, and Snake scores.
- **Database Seeding**: `python manage.py seed_demo` (safe to run repeatedly).

## Future Ideas

- **Banner-Free Sponsors**: a sponsor's "golden die" that rarely spawns
  in Snake and grants 2x points for the match; dice faces featuring partner logos instead of
  intrusive ads.
- **Snake Leaderboard**: top 10 already works; seasonal resets
  and weekly rewards can be added.
- Multiplayer games (SusParty project: "Charades / Crocodile", etc.) as a separate section.

## Project Structure

```text
BoardSpace/   Django settings
main/         app: models, views, urls, forms, admin
  templates/main/   pages (base.html + child templates)
  static/main/      css, js, images
  management/commands/seed_demo.py   database seeding command
media/        uploaded game cover images
```
