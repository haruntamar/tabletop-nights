# 💾 Database schema

PostgreSQL 16, 13 tables, defined in [`db/schema.sql`](../db/schema.sql). The schema implements Section 6
of the [Milestone 2 report](milestones/BBF302E_Milestone2_ASLANLAR.pdf).

> [!IMPORTANT]
> A change to a table, column or constraint is a team decision. `db/schema.sql`, `db/seed.py` and the
> documentation change in the same pull request.

## The 13 tables at a glance

Colour is the feature area and its owner. An arrow points from a foreign key to the table it references.
A dotted arrow is a nullable reference that becomes `NULL` when the user is deleted.

```mermaid
flowchart LR
    user_profiles:::accounts --> users:::accounts
    collection_items:::catalog --> users
    collection_items --> games:::catalog
    game_categories:::catalog --> games
    game_categories --> categories:::catalog
    venues:::events -.-> users
    events:::events -.-> users
    events --> venues
    event_registrations:::regs --> events
    event_registrations --> users
    event_games:::regs --> events
    event_games --> collection_items
    play_sessions:::plays --> events
    play_sessions --> games
    play_sessions -.-> users
    play_results:::plays --> play_sessions
    play_results --> users
    game_reviews:::plays --> users
    game_reviews --> games
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

| Area | Owner | Tables |
|---|---|---|
| ![Accounts](https://img.shields.io/badge/Accounts-4263EB?style=flat-square) | Harun Yahya Tamar | `users`, `user_profiles` |
| ![Catalog](https://img.shields.io/badge/Catalog_and_collections-0CA678?style=flat-square) | Osman Nurullah Okutan | `games`, `categories`, `game_categories`, `collection_items` |
| ![Events](https://img.shields.io/badge/Venues_and_events-F08C00?style=flat-square) | Muhammet Böler | `venues`, `events` |
| ![Registrations](https://img.shields.io/badge/Registrations-9C36B5?style=flat-square) | Ahmet Arif Akçay | `event_registrations`, `event_games` |
| ![Plays](https://img.shields.io/badge/Plays_and_reviews-E03131?style=flat-square) | Efe Bekteş | `play_sessions`, `play_results`, `game_reviews` |

## ER diagram

Cardinalities and every column. `||` is exactly one, `o{` is zero or many, `|o` is zero or one.

```mermaid
erDiagram
    users ||--|| user_profiles : has
    users ||--o{ collection_items : owns
    games ||--o{ collection_items : "is copy of"
    games ||--o{ game_categories : "is tagged"
    categories ||--o{ game_categories : groups
    users |o--o{ venues : creates
    users |o--o{ events : hosts
    venues ||--o{ events : holds
    events ||--o{ event_registrations : receives
    users ||--o{ event_registrations : makes
    events ||--o{ event_games : plans
    collection_items ||--o{ event_games : "is brought to"
    events ||--o{ play_sessions : includes
    games ||--o{ play_sessions : "is played in"
    users |o--o{ play_sessions : records
    play_sessions ||--o{ play_results : "is scored by"
    users ||--o{ play_results : earns
    users ||--o{ game_reviews : writes
    games ||--o{ game_reviews : receives

    users {
        int user_id PK
        varchar username UK
        varchar email UK
        varchar password_hash
        varchar role
        boolean is_active
        timestamptz created_at
        timestamptz last_login_at
    }
    user_profiles {
        int user_id PK, FK
        varchar display_name
        varchar city
        varchar district
        varchar bio
        varchar experience_level
        timestamptz updated_at
    }
    games {
        int game_id PK
        varchar name
        smallint publication_year
        smallint min_players
        smallint max_players
        smallint min_playtime
        smallint max_playtime
        smallint min_age
        text description
        timestamptz created_at
    }
    categories {
        int category_id PK
        varchar name UK
        varchar description
    }
    game_categories {
        int game_id PK, FK
        int category_id PK, FK
    }
    collection_items {
        int item_id PK
        int user_id FK
        int game_id FK
        varchar condition
        varchar note
        timestamptz added_at
    }
    venues {
        int venue_id PK
        int created_by FK
        varchar name
        varchar venue_type
        varchar city
        varchar district
        varchar address
        smallint capacity
        timestamptz created_at
    }
    events {
        int event_id PK
        int host_id FK
        int venue_id FK
        varchar title
        text description
        timestamptz start_time
        timestamptz end_time
        smallint max_players
        varchar experience_level
        varchar status
        timestamptz created_at
        timestamptz updated_at
    }
    event_registrations {
        int event_id PK, FK
        int user_id PK, FK
        varchar status
        varchar attendance
        timestamptz registered_at
        timestamptz updated_at
    }
    event_games {
        int event_id PK, FK
        int item_id PK, FK
        varchar status
        timestamptz added_at
    }
    play_sessions {
        int session_id PK
        int event_id FK
        int game_id FK
        int recorded_by FK
        timestamptz started_at
        smallint duration_minutes
        varchar notes
        timestamptz created_at
    }
    play_results {
        int session_id PK, FK
        int user_id PK, FK
        int score
        boolean is_winner
    }
    game_reviews {
        int user_id PK, FK
        int game_id PK, FK
        smallint rating
        varchar comment
        timestamptz created_at
        timestamptz updated_at
    }
```

## What each table is for

| Table | One row is | Key |
|---|---|---|
| `users` | A login: username, e-mail, password hash, role, active flag | `user_id` |
| `user_profiles` | The public profile of a user, 1:1 with `users` | `user_id` |
| `games` | A game in the shared catalog | `game_id` |
| `categories` | A game category | `category_id` |
| `game_categories` | A game belonging to a category (M:N) | (`game_id`, `category_id`) |
| `collection_items` | A copy of a game that a user owns | `item_id` |
| `venues` | A place where game nights happen | `venue_id` |
| `events` | A game night at a venue | `event_id` |
| `event_registrations` | A user's place at an event: confirmed, waitlisted or cancelled | (`event_id`, `user_id`) |
| `event_games` | A copy offered for an event: pending, approved or rejected | (`event_id`, `item_id`) |
| `play_sessions` | One game played at an event | `session_id` |
| `play_results` | One player's score and result in a play | (`session_id`, `user_id`) |
| `game_reviews` | A user's rating of a game, at most one per user and game | (`user_id`, `game_id`) |

## Tables, column by column

Taken from `db/schema.sql`. Open the table you need.

<details>
<summary><code>users</code> · 8 columns · accounts</summary>

| Column | Type | Rules |
|---|---|---|
| `user_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `username` | `VARCHAR(30)` | `NOT NULL UNIQUE CHECK (char_length(username) >= 3)` |
| `email` | `VARCHAR(255)` | `NOT NULL UNIQUE CHECK (email = lower(email))` |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` |
| `role` | `VARCHAR(10)` | `NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin'))` |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |
| `last_login_at` | `TIMESTAMPTZ` |  |

</details>

<details>
<summary><code>user_profiles</code> · 7 columns · accounts</summary>

| Column | Type | Rules |
|---|---|---|
| `user_id` | `INT` | `PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE` |
| `display_name` | `VARCHAR(50)` | `NOT NULL` |
| `city` | `VARCHAR(50)` | `NOT NULL DEFAULT 'İstanbul'` |
| `district` | `VARCHAR(50)` |  |
| `bio` | `VARCHAR(500)` |  |
| `experience_level` | `VARCHAR(12)` | `NOT NULL DEFAULT 'beginner' CHECK (experience_level IN ('beginner', 'intermediate', 'experienced'))` |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

</details>

<details>
<summary><code>games</code> · 10 columns · catalog</summary>

| Column | Type | Rules |
|---|---|---|
| `game_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `name` | `VARCHAR(150)` | `NOT NULL` |
| `publication_year` | `SMALLINT` | `CHECK (publication_year BETWEEN 1800 AND 2100)` |
| `min_players` | `SMALLINT` | `NOT NULL CHECK (min_players >= 1)` |
| `max_players` | `SMALLINT` | `NOT NULL` |
| `min_playtime` | `SMALLINT` | `NOT NULL CHECK (min_playtime > 0)` |
| `max_playtime` | `SMALLINT` | `NOT NULL` |
| `min_age` | `SMALLINT` | `NOT NULL DEFAULT 0 CHECK (min_age BETWEEN 0 AND 21)` |
| `description` | `TEXT` |  |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

Table rules:

- `CONSTRAINT games_players_range  CHECK (max_players >= min_players)`
- `CONSTRAINT games_playtime_range CHECK (max_playtime >= min_playtime)`
- `CONSTRAINT games_name_year_uq   UNIQUE NULLS NOT DISTINCT (name, publication_year)`: two games with the
  same name and no year count as duplicates too (PostgreSQL 15+)

</details>

<details>
<summary><code>categories</code> · 3 columns · catalog</summary>

| Column | Type | Rules |
|---|---|---|
| `category_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `name` | `VARCHAR(50)` | `NOT NULL UNIQUE` |
| `description` | `VARCHAR(255)` |  |

</details>

<details>
<summary><code>game_categories</code> · 2 columns · catalog</summary>

| Column | Type | Rules |
|---|---|---|
| `game_id` | `INT` | `NOT NULL REFERENCES games(game_id) ON DELETE CASCADE` |
| `category_id` | `INT` | `NOT NULL REFERENCES categories(category_id) ON DELETE CASCADE` |

Table rules:

- `PRIMARY KEY (game_id, category_id)`

</details>

<details>
<summary><code>collection_items</code> · 6 columns · catalog</summary>

| Column | Type | Rules |
|---|---|---|
| `item_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `user_id` | `INT` | `NOT NULL REFERENCES users(user_id) ON DELETE CASCADE` |
| `game_id` | `INT` | `NOT NULL REFERENCES games(game_id) ON DELETE RESTRICT` |
| `condition` | `VARCHAR(10)` | `NOT NULL DEFAULT 'good' CHECK (condition IN ('new', 'good', 'worn'))` |
| `note` | `VARCHAR(255)` |  |
| `added_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

Table rules:

- `CONSTRAINT collection_items_user_game_uq UNIQUE (user_id, game_id)`

</details>

<details>
<summary><code>venues</code> · 9 columns · events</summary>

| Column | Type | Rules |
|---|---|---|
| `venue_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `created_by` | `INT` | `NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT` |
| `name` | `VARCHAR(100)` | `NOT NULL` |
| `venue_type` | `VARCHAR(10)` | `NOT NULL CHECK (venue_type IN ('home', 'cafe', 'club', 'other'))` |
| `city` | `VARCHAR(50)` | `NOT NULL` |
| `district` | `VARCHAR(50)` | `NOT NULL` |
| `address` | `VARCHAR(255)` | `NOT NULL` |
| `capacity` | `SMALLINT` | `NOT NULL CHECK (capacity BETWEEN 2 AND 100)` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

</details>

<details>
<summary><code>events</code> · 12 columns · events</summary>

| Column | Type | Rules |
|---|---|---|
| `event_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `host_id` | `INT` | `NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT` |
| `venue_id` | `INT` | `NOT NULL REFERENCES venues(venue_id) ON DELETE RESTRICT` |
| `title` | `VARCHAR(100)` | `NOT NULL` |
| `description` | `TEXT` |  |
| `start_time` | `TIMESTAMPTZ` | `NOT NULL` |
| `end_time` | `TIMESTAMPTZ` | `NOT NULL` |
| `max_players` | `SMALLINT` | `NOT NULL CHECK (max_players BETWEEN 2 AND 30)` |
| `experience_level` | `VARCHAR(12)` | `NOT NULL DEFAULT 'any' CHECK (experience_level IN ('any', 'beginner', 'intermediate', 'experienced'))` |
| `status` | `VARCHAR(10)` | `NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'cancelled'))` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

Table rules:

- `CONSTRAINT events_time_order CHECK (end_time > start_time)`

</details>

<details>
<summary><code>event_registrations</code> · 6 columns · registrations</summary>

| Column | Type | Rules |
|---|---|---|
| `event_id` | `INT` | `NOT NULL REFERENCES events(event_id) ON DELETE CASCADE` |
| `user_id` | `INT` | `NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT` |
| `status` | `VARCHAR(10)` | `NOT NULL CHECK (status IN ('confirmed', 'waitlisted', 'cancelled'))` |
| `attendance` | `VARCHAR(8)` | `CHECK (attendance IN ('attended', 'no_show'))` |
| `registered_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

Table rules:

- `PRIMARY KEY (event_id, user_id)`
- `CONSTRAINT event_registrations_attendance_confirmed CHECK (attendance IS NULL OR status = 'confirmed')`

</details>

<details>
<summary><code>event_games</code> · 4 columns · registrations</summary>

| Column | Type | Rules |
|---|---|---|
| `event_id` | `INT` | `NOT NULL REFERENCES events(event_id) ON DELETE CASCADE` |
| `item_id` | `INT` | `NOT NULL REFERENCES collection_items(item_id) ON DELETE CASCADE` |
| `status` | `VARCHAR(10)` | `NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected'))` |
| `added_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

Table rules:

- `PRIMARY KEY (event_id, item_id)`

</details>

<details>
<summary><code>play_sessions</code> · 8 columns · plays</summary>

| Column | Type | Rules |
|---|---|---|
| `session_id` | `INT` | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `event_id` | `INT` | `NOT NULL REFERENCES events(event_id) ON DELETE CASCADE` |
| `game_id` | `INT` | `NOT NULL REFERENCES games(game_id) ON DELETE RESTRICT` |
| `recorded_by` | `INT` | `NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT` |
| `started_at` | `TIMESTAMPTZ` |  |
| `duration_minutes` | `SMALLINT` | `CHECK (duration_minutes BETWEEN 1 AND 1440)` |
| `notes` | `VARCHAR(255)` |  |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

</details>

<details>
<summary><code>play_results</code> · 4 columns · plays</summary>

| Column | Type | Rules |
|---|---|---|
| `session_id` | `INT` | `NOT NULL REFERENCES play_sessions(session_id) ON DELETE CASCADE` |
| `user_id` | `INT` | `NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT` |
| `score` | `INT` |  |
| `is_winner` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |

Table rules:

- `PRIMARY KEY (session_id, user_id)`

</details>

<details>
<summary><code>game_reviews</code> · 6 columns · plays</summary>

| Column | Type | Rules |
|---|---|---|
| `user_id` | `INT` | `NOT NULL REFERENCES users(user_id) ON DELETE CASCADE` |
| `game_id` | `INT` | `NOT NULL REFERENCES games(game_id) ON DELETE CASCADE` |
| `rating` | `SMALLINT` | `NOT NULL CHECK (rating BETWEEN 1 AND 5)` |
| `comment` | `VARCHAR(1000)` |  |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT now()` |

Table rules:

- `PRIMARY KEY (user_id, game_id)`

</details>


## What happens on delete

Deleting a user is the interesting case: personal data goes, shared history stays.

```mermaid
flowchart LR
    U(["DELETE FROM users<br/>WHERE user_id = …"]):::accounts

    U == CASCADE ==> P["user_profiles<br/>row deleted"]:::accounts
    U == CASCADE ==> CI["collection_items<br/>rows deleted"]:::catalog
    CI == CASCADE ==> EG["event_games<br/>offers of those copies deleted"]:::regs
    U == CASCADE ==> ER["event_registrations<br/>rows deleted"]:::regs
    U == CASCADE ==> PR["play_results<br/>rows deleted"]:::plays
    U == CASCADE ==> GR["game_reviews<br/>rows deleted"]:::plays

    U -. "SET NULL" .-> V["venues<br/>kept, created_by = NULL"]:::events
    U -. "SET NULL" .-> E["events<br/>kept, host_id = NULL"]:::events
    U -. "SET NULL" .-> PS["play_sessions<br/>kept, recorded_by = NULL"]:::plays
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

Thick arrows delete, dotted arrows keep the row and clear the reference. Before the account is deleted,
the user's upcoming events are cancelled in the same transaction (FR-03).

| When this is deleted | These follow | These block it or stay |
|---|---|---|
| A **user** | profile, collection items, reviews (`CASCADE`) | venues, events, registrations, play sessions and play results stay and are reassigned to the anonymous sentinel user `user_id = 0` (`ON DELETE SET DEFAULT`, with `users_preserve_deleted_history` preventing duplicate composite keys and preserving winners) |
| A **game** | category links, reviews (`CASCADE`) | blocked while any collection item or play session refers to it (`RESTRICT`) |
| A **category** | its game links (`CASCADE`) | |
| A **collection item** | its event game offers (`CASCADE`) | |
| A **venue** | | blocked while any event uses it (`RESTRICT`) |
| An **event** | registrations, event games, play sessions and their results (`CASCADE`) | |
| A **play session** | its results (`CASCADE`) | |

> [!WARNING]
> `RESTRICT` is deliberate. A game that someone owns or has played cannot be deleted from the catalog, and
> a venue with events cannot be deleted. The application catches the error and explains it to the user.

## Rules the database enforces

Three kinds of rule, from the simplest tool that can express each one.

| Kind of rule | Tool | Examples |
|---|---|---|
| About one row | `CHECK`, `NOT NULL` | `max_players >= min_players` · `end_time > start_time` · `rating BETWEEN 1 AND 5` · attendance only on confirmed registrations |
| About a set of rows | `UNIQUE`, `PRIMARY KEY` | one profile per user · one copy of a game per collection · one registration per user and event · one review per user and game |
| About two tables | trigger, or the transaction that writes | event size against venue capacity (trigger) · seat limit (row lock) · reviews only after playing (`EXISTS` in the insert) |

### The capacity trigger

One rule spans two tables, so a CHECK constraint cannot express it. For every event $e$ at venue $v_e$:

```math
2 \;\le\; \texttt{max\_players}(e) \;\le\; \min\bigl(30,\ \texttt{capacity}(v_e)\bigr)
```

The bounds 2 and 30 are a CHECK constraint on `events`. The comparison with the venue is the trigger:

```mermaid
flowchart LR
    W["INSERT INTO events, or<br/>UPDATE OF max_players, venue_id"]:::events --> T["BEFORE trigger<br/>check_event_capacity()"]:::db
    T --> R["Read venues.capacity<br/>of NEW.venue_id"]:::events
    R --> D{"Is NEW.max_players<br/>above the capacity?"}:::db
    D -- no --> OK(["Row is written"]):::events
    D -- yes --> X(["RAISE EXCEPTION<br/>ERRCODE check_violation"]):::db
    X --> A["Application shows the message<br/>like any constraint error"]:::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

```sql
CREATE TRIGGER events_capacity_check
    BEFORE INSERT OR UPDATE OF max_players, venue_id ON events
    FOR EACH ROW EXECUTE FUNCTION check_event_capacity();

CREATE TRIGGER venues_capacity_check
    BEFORE UPDATE OF capacity ON venues
    FOR EACH ROW EXECUTE FUNCTION check_venue_capacity();
```

Both directions are enforced in the database: inserting/updating an event checks that `max_players <= venues.capacity`, and lowering `venues.capacity` checks that it does not drop below the largest `max_players` among scheduled events at that venue.

### The seat limit

With $C(e)$ the set of confirmed registrations of event $e$, this holds at every moment, even when two
people register at the same time:

```math
|C(e)| \;\le\; \texttt{max\_players}(e)
\qquad\qquad
\text{free seats}(e) \;=\; \texttt{max\_players}(e) - |C(e)|
```

Free seats are computed by a query and never stored, so they cannot disagree with the registrations. How
the row lock guarantees the inequality is shown step by step in
[Registrations and waitlist](Registrations-and-Waitlist.md).

## Indexes

Besides the indexes that primary keys and UNIQUE constraints create:

| Index | Columns | Supports |
|---|---|---|
| `idx_games_name_trgm` | `games USING gin (name gin_trgm_ops)` | catalog search by name: `ILIKE '%text%'` (pg_trgm) |
| `idx_games_players` | `games (min_players, max_players)` | catalog filter by player count |
| `idx_events_start_time` | `events (start_time)` | upcoming events |
| `idx_venues_district` | `venues (district)` | event filter by district |
| `idx_collection_items_game` | `collection_items (game_id)` | owners of a game |
| `idx_event_reg_user` | `event_registrations (user_id)` | a user's events |
| `idx_play_sessions_game` | `play_sessions (game_id)` | game statistics |
| `idx_play_results_user` | `play_results (user_id)` | personal play history |

## Design choices

| Choice | Reason |
|---|---|
| `TIMESTAMPTZ` everywhere | Times are stored with time zone and shown in `Europe/Istanbul` |
| `VARCHAR` with a CHECK list instead of ENUM types | A new status value is a simple change to the constraint |
| Identity columns (`GENERATED ALWAYS AS IDENTITY`) | Surrogate keys that the application cannot set by accident |
| Login data and public profile in two tables | Public profile data is kept apart from e-mail, password hash and role; this is also the 1:1 relationship of the design |
| Computed, not stored | Free seats, waitlist positions, owner counts, average ratings and win rates are computed by queries, so they cannot become inconsistent |

## Sample data

[`db/seed.py`](../db/seed.py) creates the tables and fills them in dependency order with parameterized
INSERT statements, inside one transaction, with a fixed random seed. A table is filled only after every
table it references.

```mermaid
flowchart LR
    C["categories<br/>games<br/>game_categories"]:::catalog --> U["users<br/>user_profiles"]:::accounts
    U --> CI["collection_items"]:::catalog --> V["venues"]:::events --> E["events"]:::events
    E --> R["event_registrations"]:::regs --> EG["event_games"]:::regs
    EG --> PS["play_sessions<br/>play_results"]:::plays --> GR["game_reviews"]:::plays
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

| Table | Rows | Share of the largest table | Source |
|---|---:|---|---|
| `users`, `user_profiles` | 100 | `█` | popular Turkish first names and common surnames (lists in `db/seed.py`), and the `admin` and `demo` test accounts |
| `categories` | 20 | `▏` | [`db/data/categories.csv`](../db/data/categories.csv) |
| `games` | 519 | `██████` | [`db/data/games.csv`](../db/data/games.csv), real board games |
| `game_categories` | 958 | `████████████` | from the CSV |
| `collection_items` | 1,142 | `██████████████` | generated |
| `venues` | 50 | `▌` | generated, in Istanbul districts |
| `events` | 200 | `██` | generated, about 65 % past and 35 % upcoming, with titles that fit their day, hour, length and level |
| `event_registrations` | 1,965 | `████████████████████████` | generated |
| `event_games` | 626 | `████████` | generated |
| `play_sessions` | 539 | `███████` | generated, none starting after its game night ended |
| `play_results` | 1,945 | `████████████████████████` | generated |
| `game_reviews` | 416 | `█████` | generated |

> [!NOTE]
> The generated data obeys the application's rules, and this was checked with SQL: no event is over its
> player limit, game copies come only from the host or confirmed participants, results exist only for
> attendees, reviews only for games the user has played, every play session has exactly one winner, and
> player counts are within each game's range.
