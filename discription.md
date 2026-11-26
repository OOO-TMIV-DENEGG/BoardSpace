## Database Design and Documentation

### Entity and Attribute Identification:
1. **Games** — Board game catalog
2. **Users** — System accounts for organizers, game hosts, and registered players (optional)
3. **Events** — Game night (event) schedule
4. **Registrations** — Participant registrations for specific game nights (bookings)

---

### Table Design:

#### Table name: Games
- **Description:** Stores the club's board game catalog
- **Attributes:**
  - `GameID`: INTEGER, PK, NOT NULL — Unique game identifier.
  - `Title`: VARCHAR(200), NOT NULL, UNIQUE — Game title (displayed in the catalog and event schedule).
  - `Description`: TEXT, NOT NULL — Detailed description, rules, or atmosphere of the game for beginners.
  - `MinPlayers`: INTEGER, NOT NULL, CHECK (MinPlayers > 0) — Minimum number of players.
  - `MaxPlayers`: INTEGER, NOT NULL, CHECK (MaxPlayers >= MinPlayers) — Maximum number of players.
  - `Image`: VARCHAR(255) — URL or path to the game box/gameplay photo.
- **Constraints:**
  - `PK_Games`: PRIMARY KEY (GameID)
  - `UQ_GameTitle`: UNIQUE (Title)
  - `CHK_Players`: CHECK (MaxPlayers >= MinPlayers)

#### Table name: Users (Django Auth / `auth_user`)
- **Description:** Stores user accounts (organizer Igor, game hosts, and players who chose to create an account)
- **Attributes:**
  - `id`: INTEGER, PK, NOT NULL — Unique user identifier.
  - `username`: VARCHAR(150), NOT NULL, UNIQUE — Username / login.
  - `email`: VARCHAR(254), UNIQUE — Email address.
  - `is_staff`: BOOLEAN, NOT NULL — Admin panel access flag (for Igor and game hosts).
- **Constraints:**
  - `PK_Users`: PRIMARY KEY (id)
  - `UQ_Username`: UNIQUE (username)

#### Table name: Events
- **Description:** Stores information about scheduled game nights (sessions)
- **Attributes:**
  - `EventID`: INTEGER, PK, NOT NULL — Unique identifier for a specific game night.
  - `GameID`: INTEGER, FK (REFERENCES Games), NOT NULL — Foreign key linking the event to a game from the catalog.
  - `HostID`: INTEGER, FK (REFERENCES Users), NOT NULL — Foreign key referencing the user (game host or organizer Igor) running the session.
  - `DateTime`: TIMESTAMP, NOT NULL — Exact start date and time of the session.
  - `MaxSeats`: INTEGER, NOT NULL, CHECK (MaxSeats > 0) — Seat limit at the table for this game night.
  - `TableInfo`: VARCHAR(50) — Location details (e.g., "Table #1, by the window").
- **Constraints:**
  - `PK_Events`: PRIMARY KEY (EventID)
  - `FK_Events_Games`: FOREIGN KEY (GameID) REFERENCES Games (GameID) ON DELETE CASCADE
  - `FK_Events_Users`: FOREIGN KEY (HostID) REFERENCES Users (id)

#### Table name: Registrations
- **Description:** Stores participant bookings for game nights (both from guests and registered users)
- **Attributes:**
  - `RegistrationID`: INTEGER, PK, NOT NULL — Unique identifier for a specific booking.
  - `EventID`: INTEGER, FK (REFERENCES Events), NOT NULL — Foreign key pointing to the game night.
  - `UserID`: INTEGER, FK (REFERENCES Users), NULL — Foreign key referencing the player's account (populated if the user is authenticated; remains `NULL` for guests).
  - `FullName`: VARCHAR(150), NOT NULL — Participant's full name (for check-in at the club).
  - `Age`: INTEGER, NOT NULL, CHECK (Age > 0) — Participant's age.
  - `Phone`: VARCHAR(20), NOT NULL — Phone number for contact and booking confirmation.
  - `CreatedAt`: TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP — Date and time the booking was created (automatic).
- **Constraints:**
  - `PK_Registrations`: PRIMARY KEY (RegistrationID)
  - `FK_Registrations_Events`: FOREIGN KEY (EventID) REFERENCES Events (EventID) ON DELETE CASCADE
  - `FK_Registrations_Users`: FOREIGN KEY (UserID) REFERENCES Users (id) ON DELETE SET NULL

---

### Architectural Features:
- **Hybrid Registration System:** Creating a permanent account is not mandatory for regular players, ensuring fast "2-click" booking for newcomers. However, players who choose to register can link their bookings to their account via the optional `UserID` field (set to `NULL` for guests).
- **Organizer and Host Permissions:** Uses the `Users` model, where the administrator and game hosts have the `is_staff = True` flag enabled. The `HostID` field in the `Events` table references this table, allowing hosts to be assigned directly from the admin panel.

---

### Relationships:
- **Games – Events (One-to-Many):** One board game can be played across multiple game nights at different times, but each game night is tied to exactly one game.
  - `Events.GameID` is a foreign key referencing `Games.GameID`.
- **Users – Events (One-to-Many):** One game host can run multiple game nights, but each game night is assigned to one specific host.
  - `Events.HostID` is a foreign key referencing `Users.id`.
- **Events – Registrations (One-to-Many):** Multiple participant registrations can be created for a single game night, but each registration belongs to only one specific game night.
  - `Registrations.EventID` is a foreign key referencing `Events.EventID`.
- **Users – Registrations (One-to-Many, optional):** One registered user can have multiple bookings, while unregistered guests have no associated user record.

---
