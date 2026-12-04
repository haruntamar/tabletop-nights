# 🗄️ Database schema

PostgreSQL 16, 13 tables, defined in [`db/schema.sql`](../db/schema.sql). The schema implements Section 6
of the [Milestone 2 report](milestones/BBF302E_Milestone2_ASLANLAR.pdf). A change to a table, column or
constraint is a team decision.

## ER diagram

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

## Tables by area

### 👤 Accounts (Harun Yahya Tamar)

| Table | Purpose | Key | Rules |
|---|---|---|---|
| `users` | Login data: username, e-mail, password hash, role, active flag | `user_id` | username unique and at least 3 characters · e-mail unique and lower case · role is `user` or `admin` |
| `user_profiles` | Public profile, 1:1 with `users` | `user_id` (also FK) | experience level is `beginner`, `intermediate` or `experienced` · city defaults to İstanbul |

Login data and public profile data are kept apart, which also gives the design its 1:1 relationship.

### 🎲 Catalog and collections (Osman Nurullah Okutan)

| Table | Purpose | Key | Rules |
|---|---|---|---|
| `games` | The game catalog | `game_id` | (name, publication year) unique · `max_players >= min_players` · `max_playtime >= min_playtime` · `min_players >= 1` · `min_playtime > 0` · `min_age` 0–21 · year 1800–2100 |
| `categories` | Game categories | `category_id` | name unique |
| `game_categories` | M:N between games and categories | (`game_id`, `category_id`) | |
| `collection_items` | A copy of a game that a user owns | `item_id` | (user, game) unique · condition is `new`, `good` or `worn` |

### 📍 Venues and events (Muhammet Böler)

| Table | Purpose | Key | Rules |
|---|---|---|---|
| `venues` | A place where game nights happen | `venue_id` | type is `home`, `cafe`, `club` or `other` · capacity 2–100 |
| `events` | A game night at a venue | `event_id` | `end_time > start_time` · `max_players` 2–30 · experience level is `any`, `beginner`, `intermediate` or `experienced` · status is `scheduled` or `cancelled` · **`max_players` may not exceed the venue capacity (trigger)** |

### 🎟️ Registrations and event games (Ahmet Arif Akçay)

| Table | Purpose | Key | Rules |
|---|---|---|---|
| `event_registrations` | A user's place at an event | (`event_id`, `user_id`) | status is `confirmed`, `waitlisted` or `cancelled` · attendance is `attended`, `no_show` or empty · attendance only on confirmed registrations |
| `event_games` | A collection item offered for an event | (`event_id`, `item_id`) | status is `pending`, `approved` or `rejected` |

The waitlist position is **not stored**. It is computed from `registered_at` (Q-06), so it can never
become inconsistent after a cancellation.

### 🏆 Plays and reviews (Efe Bekteş)

| Table | Purpose | Key | Rules |
|---|---|---|---|
| `play_sessions` | One game played at an event | `session_id` | duration 1–1440 minutes |
| `play_results` | One player's result in a session | (`session_id`, `user_id`) | `is_winner` defaults to false |
| `game_reviews` | A user's rating of a game | (`user_id`, `game_id`) | rating 1–5 · one review per user and game |

## What happens on delete

| When this is deleted | These follow | These block it or stay |
|---|---|---|
| A **user** | profile, collection items, registrations, play results, reviews (`CASCADE`) | venues, events and play sessions stay with the user column set to `NULL` (`SET NULL`) |
| A **game** | category links, reviews (`CASCADE`) | blocked while any collection item or play session refers to it (`RESTRICT`) |
| A **category** | its game links (`CASCADE`) | |
| A **collection item** | its event game offers (`CASCADE`) | |
| A **venue** | | blocked while any event uses it (`RESTRICT`) |
| An **event** | registrations, event games, play sessions and their results (`CASCADE`) | |
| A **play session** | its results (`CASCADE`) | |

## The capacity trigger

One rule spans two tables, so a CHECK constraint cannot express it: an event may not allow more players
than its venue holds.

```sql
CREATE TRIGGER events_capacity_check
    BEFORE INSERT OR UPDATE OF max_players, venue_id ON events
    FOR EACH ROW EXECUTE FUNCTION check_event_capacity();
```

`check_event_capacity()` reads the venue's capacity and raises an exception with the error code
`check_violation` when `max_players` is larger, so the application handles it like any other constraint.

## Concurrency

Registering for an event locks the event row with `SELECT ... FOR UPDATE` before counting the confirmed
seats, so two people registering at the same moment can never push an event over its player limit.
Cancelling a confirmed registration and promoting the earliest waitlisted user happen in one transaction.

## Indexes

Besides the indexes that primary keys and UNIQUE constraints create:

| Index | Columns | Supports |
|---|---|---|
| `idx_games_name` | `games (name)` | catalog search |
| `idx_games_players` | `games (min_players, max_players)` | catalog filter by player count |
| `idx_events_start_time` | `events (start_time)` | upcoming events |
| `idx_venues_district` | `venues (district)` | event filter by district |
| `idx_collection_items_game` | `collection_items (game_id)` | owners of a game |
| `idx_event_reg_user` | `event_registrations (user_id)` | a user's events |
| `idx_play_sessions_game` | `play_sessions (game_id)` | game statistics |
| `idx_play_results_user` | `play_results (user_id)` | personal play history |

## Design choices

- **`TIMESTAMPTZ` everywhere.** Times are stored with time zone and shown in `Europe/Istanbul`.
- **`VARCHAR` with a CHECK list instead of ENUM types.** A new status value is a simple change to the
  constraint.
- **Identity columns** (`GENERATED ALWAYS AS IDENTITY`) for surrogate keys.
- **Computed, not stored.** Free seats, waitlist positions, owner counts and average ratings are computed
  by queries, never kept in a column.

## Sample data

[`db/seed.py`](../db/seed.py) creates the tables and fills them in dependency order with parameterized
INSERT statements, inside one transaction, with a fixed random seed.

| Table | Rows | Source |
|---|---|---|
| `users`, `user_profiles` | 100 | Faker (`tr_TR`) and the `admin` and `demo` test accounts |
| `games` | 118 | [`db/data/games.csv`](../db/data/games.csv), real board games |
| `categories` | 20 | [`db/data/categories.csv`](../db/data/categories.csv) |
| `collection_items` | ~1,200 | generated |
| `venues` | 50 | generated, in İstanbul districts |
| `events` | 200 | generated, past and upcoming |
| `event_registrations` | ~2,000 | generated |
| `event_games` | ~600 | generated |
| `play_sessions` | ~400 | generated |
| `play_results` | ~1,300 | generated |
| `game_reviews` | ~320 | generated |

The generated data obeys the application's rules, and this was checked with SQL: no event is over its
player limit, game copies come only from the host or confirmed participants, results exist only for
attendees, reviews only for games the user has played, every play session has exactly one winner, and
player counts are within each game's range.
