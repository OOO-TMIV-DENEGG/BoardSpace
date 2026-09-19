## Проектирование базы данных и документация

### Идентификация сущностей и атрибутов:
1. **Games** — Каталог настольных игр
2. **Users (Django Auth)** — Системные аккаунты для организаторов, ведущих и зарегистрированных игроков (опционально)
3. **Events** — Расписание игротек (событий)
4. **Registrations** — Записи участников на конкретные игротеки (бронирования)

---

### Проектирование таблиц:

#### Table name: Games
* **Description:** Хранит каталог настольных игр клуба
* **Attributes:**
  * `GameID`: INTEGER, PK, NOT NULL — Уникальный идентификатор игры.
  * `Title`: VARCHAR(200), NOT NULL, UNIQUE — Название игры (отображается в каталоге и афише).
  * `Description`: TEXT, NOT NULL — Подробное описание, правила или атмосфера игры для новичков.
  * `MinPlayers`: INTEGER, NOT NULL, CHECK (MinPlayers > 0) — Минимальное число участников.
  * `MaxPlayers`: INTEGER, NOT NULL, CHECK (MaxPlayers >= MinPlayers) — Максимальное число участников.
  * `Image`: VARCHAR(255) — Ссылка или путь к фотографии коробки/процесса игры.
* **Constraints:**
  * `PK_Games`: PRIMARY KEY (GameID)
  * `UQ_GameTitle`: UNIQUE (Title)
  * `CHK_Players`: CHECK (MaxPlayers >= MinPlayers)

#### Table name: Users (Django Auth / `auth_user`)
* **Description:** Хранит учетные записи пользователей (организатора Игоря, ведущих и игроков, по желанию создавших аккаунт)
* **Attributes:**
  * `id`: INTEGER, PK, NOT NULL — Уникальный идентификатор пользователя.
  * `username`: VARCHAR(150), NOT NULL, UNIQUE — Имя пользователя / логин.
  * `email`: VARCHAR(254), UNIQUE — Электронная почта.
  * `is_staff`: BOOLEAN, NOT NULL — Флаг доступа к панели администратора (для Игоря и ведущих).
* **Constraints:**
  * `PK_Users`: PRIMARY KEY (id)
  * `UQ_Username`: UNIQUE (username)

#### Table name: Events
* **Description:** Хранит информацию о запланированных игротеках (сессиях)
* **Attributes:**
  * `EventID`: INTEGER, PK, NOT NULL — Уникальный идентификатор конкретной игротеки.
  * `GameID`: INTEGER, FK (REFERENCES Games), NOT NULL — Внешний ключ, связывающий событие с игрой из каталога.
  * `HostID`: INTEGER, FK (REFERENCES Users), NOT NULL — Внешний ключ на пользователя (ведущего или организатора Игоря), который проводит игротеку.
  * `DateTime`: TIMESTAMP, NOT NULL — Дата и точное время начала встречи.
  * `MaxSeats`: INTEGER, NOT NULL, CHECK (MaxSeats > 0) — Лимит мест за столом для этой игротеки.
  * `TableInfo`: VARCHAR(50) — Уточнение места (например, «Стол №1, у окна»).
* **Constraints:**
  * `PK_Events`: PRIMARY KEY (EventID)
  * `FK_Events_Games`: FOREIGN KEY (GameID) REFERENCES Games (GameID) ON DELETE CASCADE
  * `FK_Events_Users`: FOREIGN KEY (HostID) REFERENCES Users (id)

#### Table name: Registrations
* **Description:** Хранит информацию о записях участников на игротеки (как от гостей, так и от зарегистрированных пользователей)
* **Attributes:**
  * `RegistrationID`: INTEGER, PK, NOT NULL — Уникальный идентификатор конкретной брони.
  * `EventID`: INTEGER, FK (REFERENCES Events), NOT NULL — Внешний ключ, указывающий на игротеку.
  * `UserID`: INTEGER, FK (REFERENCES Users), NULL — Внешний ключ на аккаунт игрока (заполняется, если пользователь авторизован; для гостей остается `NULL`).
  * `FullName`: VARCHAR(150), NOT NULL — Фамилия и имя участника (для встречи в клубе).
  * `Age`: INTEGER, NOT NULL, CHECK (Age > 0) — Возраст участника.
  * `Phone`: VARCHAR(20), NOT NULL — Номер телефона для связи и подтверждения брони.
  * `CreatedAt`: TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP — Дата и время создания записи (автоматически).
* **Constraints:**
  * `PK_Registrations`: PRIMARY KEY (RegistrationID)
  * `FK_Registrations_Events`: FOREIGN KEY (EventID) REFERENCES Events (EventID) ON DELETE CASCADE
  * `FK_Registrations_Users`: FOREIGN KEY (UserID) REFERENCES Users (id) ON DELETE SET NULL

---

### Архитектурные особенности:
* **Гибридная система регистрации:** Создание постоянного аккаунта для обычных игроков не является обязательным, что обеспечивает быстрое бронирование «в 2 клика» для новичков. Однако те игроки, которые решили зарегистрироваться, могут привязывать свои брони к аккаунту через необязательное поле `UserID` (со значением `NULL` для гостей).
* **Права организатора и ведущих:** Используется модель пользователей (`Users`), где у администратора и ведущих активирован флаг `is_staff = True`. Поле `HostID` в таблице `Events` ссылается на эту таблицу, позволяя назначать ведущих из панели управления.

---

### Взаимосвязи:
* **Games – Events (Один-ко-многим):** одна настольная игра может проводиться на множестве игротек в разное время, но каждая игротека привязана ровно к одной игре.
  * `Events.GameID` является внешним ключом, ссылающимся на `Games.GameID`.
* **Users – Events (Один-ко-многим):** один ведущий может проводить множество игротек, но каждая игротека закреплена за конкретным ведущим.
  * `Events.HostID` является внешним ключом, ссылающимся на `Users.id`.
* **Events – Registrations (Один-ко-многим):** на одну игротеку может быть создано множество записей от участников, но каждая запись относится только к одной конкретной игротеке.
  * `Registrations.EventID` является внешним ключом, ссылающимся на `Events.EventID`.
* **Users – Registrations (Один-ко-многим, опционально):** один зарегистрированный пользователь может иметь множество бронирований, при этом для незарегистрированных гостей связь отсутствует (`NULL`).
  * `Registrations.UserID` является внешним ключом, ссылающимся на `Users.id`.

---