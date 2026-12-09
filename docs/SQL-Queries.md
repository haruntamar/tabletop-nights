# 🔎 SQL queries

Every statement in this project is written by hand and run through psycopg2 with parameters. Each member
has one file in [`db/sql/`](../db/sql) with the CRUD operations of his tables and his complex queries.

> [!TIP]
> The files run in `psql` from top to bottom, and write operations are wrapped in `BEGIN ... ROLLBACK`, so
> running a file never changes the data:
> `docker exec -i tabletop_db psql -U tabletop -d tabletop < db/sql/efe_plays.sql`

## The nine complex queries

| Query | What it answers | Owner | Used by a page |
|---|---|---|:---:|
| **Q-01** | Admin user overview: events hosted, attended, no-shows and no-show rate for every user | ![Harun](https://img.shields.io/badge/Harun-4263EB?style=flat-square) | ![live][live] `/admin/users` |
| **Q-02** | Monthly activity report: new users, events created, plays recorded, average confirmed participants | ![Harun](https://img.shields.io/badge/Harun-4263EB?style=flat-square) | ![live][live] `/admin/report` |
| **Q-03** | Catalog search with optional filters, owner count and average rating | ![Osman](https://img.shields.io/badge/Osman-0CA678?style=flat-square) | ![live][live] `/games/` |
| **Q-04** | Upcoming events with free seats, filtered by district, level or planned game | ![Muhammet](https://img.shields.io/badge/Muhammet-F08C00?style=flat-square) | ![live][live] `/events/` |
| **Q-05** | Venue popularity: events held and average fill rate in the last 90 days | ![Muhammet](https://img.shields.io/badge/Muhammet-F08C00?style=flat-square) | ![live][live] `/venues/popular` |
| **Q-06** | Waitlist of an event with each user's position | ![Ahmet](https://img.shields.io/badge/Ahmet-9C36B5?style=flat-square) | ![live][live] `/events/<id>/participants` |
| **Q-07** | Reliability of an event's participants: past attendance and no-shows at other events | ![Ahmet](https://img.shields.io/badge/Ahmet-9C36B5?style=flat-square) | ![live][live] `/events/<id>/participants`, host only |
| **Q-08** | Game statistics: times played, average players, top 3 winners per game | ![Efe](https://img.shields.io/badge/Efe-E03131?style=flat-square) | ![live][live] `/plays/games` |
| **Q-09** | Personal play history: plays, wins and win rate per game | ![Efe](https://img.shields.io/badge/Efe-E03131?style=flat-square) | ![live][live] `/plays/` |

[live]: https://img.shields.io/badge/live-2F9E44?style=flat-square

## Which query reads which table

Rows are queries, columns are the 13 tables. A query that crosses many areas is a query that needs the
whole team's schema to be right.

| | users | user_profiles | games | categories | game_categories | collection_items | venues | events | event_registrations | event_games | play_sessions | play_results | game_reviews |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **Q-01** | ● | ● | | | | | | ● | ● | | | | |
| **Q-02** | ● | | | | | | | ● | ● | | ● | | |
| **Q-03** | ● | | ● | | ● | ● | | | | | | | ● |
| **Q-04** | | | | | | ● | ● | ● | ● | ● | | | |
| **Q-05** | | | | | | | ● | ● | ● | | | | |
| **Q-06** | | ● | | | | | | | ● | | | | |
| **Q-07** | | ● | | | | | | | ● | | | | |
| **Q-08** | | ● | ● | | | | | | | | ● | ● | |
| **Q-09** | | | ● | | | | | | | | ● | ● | |

`event_registrations` is read by six of the nine queries: almost every number in the application is a
count of registrations.

## Which SQL technique each query shows

| Technique | Q-01 | Q-02 | Q-03 | Q-04 | Q-05 | Q-06 | Q-07 | Q-08 | Q-09 |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Join of three or more tables | ● | | ● | ● | ● | | ● | ● | ● |
| Aggregation with `GROUP BY` | ● | ● | ● | ● | ● | | ● | ● | ● |
| `HAVING` | | | | | ● | | | | |
| Subquery in `FROM` (pre-aggregated) | ● | ● | ● | ● | ● | | | | |
| `EXISTS` subquery | | | ● | ● | | | | | |
| Common table expressions (`WITH`) | | ● | | ● | | | | ● | |
| Window function | | | ● | | | ● | | ● | |
| Outer join (`LEFT` / `FULL OUTER`) | ● | ● | ● | ● | ● | | ● | ● | |
| Self-join | | | | | | | ● | | |
| `COUNT(*) FILTER (WHERE ...)` | ● | | | | | | ● | | |
| Conditional aggregation (`SUM(CASE ...)`) | | | | | | | | ● | ● |
| Optional filters (`NULL` switches a condition off) | | | ● | ● | | | | | |

## The queries one by one

The formulas say what a number means; the SQL says how it is computed. Open a query to read it.

<details>
<summary><b>Q-01</b> · Admin user overview</summary>

For every user *u*: events hosted, events attended, no-shows, and

```math
\text{no-show rate}(u) \;=\; 100 \times \frac{\text{no-shows}(u)}{\text{attended}(u) + \text{no-shows}(u)}
```

The two counts come from **pre-aggregated subqueries** joined with `LEFT JOIN`, so a user without any
activity still appears, with 0 instead of being dropped. `NULLIF` keeps the rate `NULL` for users with no
marked attendance.

```sql
SELECT u.user_id, u.username, p.display_name, u.role, u.is_active,
       COALESCE(h.hosted, 0)    AS events_hosted,
       COALESCE(a.attended, 0)  AS events_attended,
       COALESCE(a.no_shows, 0)  AS no_shows,
       ROUND(100.0 * a.no_shows / NULLIF(a.attended + a.no_shows, 0), 1) AS no_show_rate_pct
FROM users u
JOIN user_profiles p ON p.user_id = u.user_id
LEFT JOIN (SELECT host_id AS user_id, COUNT(*) AS hosted
           FROM events GROUP BY host_id) h ON h.user_id = u.user_id
LEFT JOIN (SELECT user_id,
                  COUNT(*) FILTER (WHERE attendance = 'attended') AS attended,
                  COUNT(*) FILTER (WHERE attendance = 'no_show')  AS no_shows
           FROM event_registrations GROUP BY user_id) a ON a.user_id = u.user_id
ORDER BY no_show_rate_pct DESC NULLS LAST, u.username
LIMIT 15 OFFSET 0;
```

</details>

<details>
<summary><b>Q-02</b> · Monthly activity report</summary>

Four independent monthly series are computed as CTEs and glued together with `FULL OUTER JOIN ... USING
(month)`, so a month appears even if only one of the four has data for it.

```mermaid
flowchart LR
    A["m_users<br/>new users per month"]:::accounts --> J{{"FULL OUTER JOIN<br/>USING (month)"}}:::db
    B["m_events<br/>events created per month"]:::events --> J
    C["m_plays<br/>plays recorded per month"]:::plays --> J
    D["m_participants<br/>average confirmed per event"]:::regs --> J
    J --> R(["One row per month"]):::db
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

The source is in [`db/sql/harun_accounts.sql`](../db/sql/harun_accounts.sql).

</details>

<details>
<summary><b>Q-03</b> · Catalog search with filters and popularity</summary>

Every filter is optional. A `NULL` parameter switches its condition off, so one statement serves every
combination of filters and no SQL is assembled from user input:

```sql
WHERE (%(q)s::text IS NULL OR g.name ILIKE '%%' || %(q)s::text || '%%')
  AND (%(players)s::int IS NULL OR %(players)s::int BETWEEN g.min_players AND g.max_players)
  AND (%(max_time)s::int IS NULL OR g.max_playtime <= %(max_time)s::int)
  AND (%(age)s::int IS NULL OR g.min_age <= %(age)s::int)
  AND (%(category)s::int IS NULL OR EXISTS (
         SELECT 1 FROM game_categories gc
         WHERE gc.game_id = g.game_id AND gc.category_id = %(category)s::int))
```

The name filter is served by the trigram index `idx_games_name_trgm` (pg_trgm, GIN): a B-tree index
only helps `'text%'`, not a match in the middle of a name.

Owner count and average rating come from aggregated subqueries. The owner count joins `users` and counts
only active users, the same rule as the owners list on the game page. `COUNT(*) OVER ()` returns the total
number of matches in the same round trip as the page of 20 rows. The full statement is
`CATALOG_SEARCH_SQL` in `app/catalog/queries.py`.

</details>

<details>
<summary><b>Q-04</b> · Upcoming events with free seats</summary>

```math
\text{free seats}(e) \;=\; \texttt{max\_players}(e) \;-\; \bigl|\{\, r \in \texttt{event\_registrations} : r.\text{event} = e,\ r.\text{status} = \text{confirmed} \,\}\bigr|
```

The count is a pre-aggregated subquery joined with `LEFT JOIN`, so an event without registrations has all
its seats free and not `NULL`. The filter "an event where this game is planned" is a correlated `EXISTS`
over `event_games` and `collection_items`. The source is in
[`db/sql/muhammet_events.sql`](../db/sql/muhammet_events.sql).

</details>

<details>
<summary><b>Q-05</b> · Venue popularity</summary>

For a venue *v* with its set of events *E* in the last 90 days:

```math
\text{fill rate}(v) \;=\; \frac{100}{|E|} \sum_{e \in E} \frac{\text{confirmed}(e)}{\texttt{max\_players}(e)}
```

This is the average of the ratios, not the ratio of the sums: a small event that was full counts as much
as a large one. `HAVING COUNT(e.event_id) >= 1` keeps only venues that held an event in the period. The
source is in [`db/sql/muhammet_events.sql`](../db/sql/muhammet_events.sql).

</details>

<details>
<summary><b>Q-06</b> · Waitlist with positions</summary>

```sql
SELECT r.event_id, p.display_name, r.status, r.registered_at,
       ROW_NUMBER() OVER (PARTITION BY r.event_id ORDER BY r.registered_at) AS waitlist_position
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = %s AND r.status = 'waitlisted'
ORDER BY waitlist_position;
```

The position is computed when it is needed and never stored. The whole story, with the race for the last
seat, is on [Registrations and waitlist](Registrations-and-Waitlist.md).

</details>

<details>
<summary><b>Q-07</b> · Participant reliability</summary>

`event_registrations` is joined **with itself**: `r` selects the confirmed participants of this event, `h`
is their history at every other event (`h.event_id <> r.event_id`).

```sql
SELECT p.display_name,
       COUNT(h.event_id) FILTER (WHERE h.attendance = 'attended') AS attended_before,
       COUNT(h.event_id) FILTER (WHERE h.attendance = 'no_show')  AS no_shows_before,
       ROUND(100.0 * COUNT(h.event_id) FILTER (WHERE h.attendance = 'no_show')
             / NULLIF(COUNT(h.attendance), 0), 1)                  AS no_show_rate_pct
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
LEFT JOIN event_registrations h ON h.user_id = r.user_id AND h.event_id <> r.event_id
WHERE r.event_id = %s AND r.status = 'confirmed'
GROUP BY r.user_id, p.display_name
ORDER BY no_shows_before DESC, attended_before DESC;
```

</details>

<details open>
<summary><b>Q-08</b> · Game statistics and top winners</summary>

Four CTEs, each one a step that can be read and tested alone. The same statement serves the "most played
games" list (every game) and the statistics page of one game.

```mermaid
flowchart LR
    PR[("play_results")]:::plays --> SS["session_size<br/>players per session"]:::plays
    PS[("play_sessions")]:::plays --> GS
    SS --> GS["game_stats<br/>times played,<br/>average players"]:::plays
    PR --> WN["wins<br/>wins per game and user"]:::plays
    PS --> WN
    WN --> RK["ranked<br/>RANK() OVER<br/>(PARTITION BY game_id)"]:::plays
    GS --> OUT(["One row per game<br/>top 3 joined with string_agg"]):::db
    RK -- "places 1 to 3" --> OUT
    G[("games")]:::catalog --> OUT
    UP[("user_profiles")]:::accounts --> OUT
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

`RANK()` and not `ROW_NUMBER()`: two players with the same number of wins share a place, so nobody is
dropped from the podium by an arbitrary tie-break.

```sql
WITH session_size AS (
    SELECT session_id, COUNT(*) AS n_players FROM play_results GROUP BY session_id
), game_stats AS (
    SELECT ps.game_id, COUNT(*) AS times_played, ROUND(AVG(ss.n_players), 2) AS avg_players
    FROM play_sessions ps JOIN session_size ss ON ss.session_id = ps.session_id
    GROUP BY ps.game_id
), wins AS (
    SELECT ps.game_id, pr.user_id, SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END) AS wins
    FROM play_sessions ps JOIN play_results pr ON pr.session_id = ps.session_id
    GROUP BY ps.game_id, pr.user_id
), ranked AS (
    SELECT game_id, user_id, wins,
           RANK() OVER (PARTITION BY game_id ORDER BY wins DESC) AS rnk
    FROM wins WHERE wins > 0
)
SELECT g.name, gs.times_played, gs.avg_players,
       string_agg(p.display_name || ' (' || r.wins || ')', ', ' ORDER BY r.rnk, p.display_name) AS top_winners
FROM game_stats gs
JOIN games g ON g.game_id = gs.game_id
LEFT JOIN ranked r        ON r.game_id = gs.game_id AND r.rnk <= 3
LEFT JOIN user_profiles p ON p.user_id = r.user_id
GROUP BY g.name, gs.times_played, gs.avg_players
ORDER BY gs.times_played DESC, g.name
LIMIT 10;
```

</details>

<details>
<summary><b>Q-09</b> · Personal play history</summary>

For user *u* and game *g*:

```math
\text{win rate}(u, g) \;=\; 100 \times \frac{\text{wins}(u, g)}{\text{plays}(u, g)}
```

```sql
SELECT g.name,
       COUNT(*)                                          AS plays,
       SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END)     AS wins,
       ROUND(SUM(CASE WHEN pr.is_winner THEN 1 ELSE 0 END)::numeric / COUNT(*) * 100, 1) AS win_rate_pct
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN games g          ON g.game_id = ps.game_id
WHERE pr.user_id = %s
GROUP BY g.game_id, g.name
ORDER BY plays DESC, g.name;
```

No division by zero is possible: a game appears only if the user has at least one result row for it.

</details>

## Functional requirements

Where the SQL of each requirement lives. The complete wording of FR-01 – FR-20 is in the
[Milestone 1 proposal](milestones/milestone1.pdf).

| FR | Feature | Tables written | File | Page |
|---|---|---|---|:---:|
| FR-01 | Register: account and profile in one transaction | users, user_profiles | `harun_accounts.sql` · `auth/queries.py` | ![live][live] |
| FR-02 | Log in, reject suspended accounts, record the login time | users | `harun_accounts.sql` · `auth/queries.py` | ![live][live] |
| FR-03 | View and edit profile, change password, delete own account | users, user_profiles | `harun_accounts.sql` · `auth/queries.py` | ![live][live] |
| FR-04 | Admin: suspend or re-activate a user, change role, reports (Q-01, Q-02) | users | `harun_accounts.sql` · `admin/queries.py` | ![live][live] |
| FR-05 | Browse and search the game catalog (Q-03) | | `osman_catalog.sql` | ![live][live] |
| FR-06 | Admin: create, edit and delete games with their categories | games, game_categories, categories | `osman_catalog.sql` | ![live][live] |
| FR-07 | Manage the personal collection | collection_items | `osman_catalog.sql` | ![live][live] |
| FR-08 | See the owners of a game | | `osman_catalog.sql` | ![live][live] |
| FR-09 | Venues: create, read, update, delete | venues | `muhammet_events.sql` · `events/queries.py` | ![live][live] |
| FR-10 | Create an event with the host's registration in one transaction | events, event_registrations | `muhammet_events.sql` · `events/queries.py` | ![live][live] |
| FR-11 | Edit, cancel or delete an event | events | `muhammet_events.sql` · `events/queries.py` | ![live][live] |
| FR-12 | Find upcoming events with free seats (Q-04, Q-05) | | `muhammet_events.sql` · `events/queries.py` | ![live][live] |
| FR-13 | Offer a game for an event, host approves it | event_games | `ahmet_registrations.sql` · `registrations/queries.py` | ![live][live] |
| FR-14 | Register for an event, with waitlist when it is full | event_registrations | `ahmet_registrations.sql` · `registrations/queries.py` | ![live][live] |
| FR-15 | Cancel a registration and promote the first waitlisted user (Q-06) | event_registrations | `ahmet_registrations.sql` · `registrations/queries.py` | ![live][live] |
| FR-16 | Host: remove a participant, mark attendance (Q-07) | event_registrations | `ahmet_registrations.sql` · `registrations/queries.py` | ![live][live] |
| FR-17 | Record a played game with players and scores in one transaction | play_sessions, play_results | `efe_plays.sql` · `plays/queries.py` | ![live][live] |
| FR-18 | Personal event and play history (Q-09) | | `efe_plays.sql` · `plays/queries.py` | ![live][live] |
| FR-19 | Game statistics and most played games (Q-08) | | `efe_plays.sql` · `plays/queries.py` | ![live][live] |
| FR-20 | Review a game you have played | game_reviews | `efe_plays.sql` · `plays/queries.py` | ![live][live] |

## Transactions worth reading

| Operation | Why it needs a transaction | File |
|---|---|---|
| Register a user (FR-01) | The `users` row and its `user_profiles` row must both exist or neither | `harun_accounts.sql` |
| Save a game (FR-06) | The game row and its category links change together | `osman_catalog.sql` |
| Create an event (FR-10) | The event and the host's confirmed registration are inserted together | `muhammet_events.sql` |
| Register for an event (FR-14) | The event row is locked with `FOR UPDATE`, seats are counted, then the registration is inserted as `confirmed` or `waitlisted` | `ahmet_registrations.sql` |
| Cancel a registration (FR-15) | The cancellation and the promotion of the first waitlisted user happen together | `ahmet_registrations.sql` |
| Record a play (FR-17) | The session and one result row per player are inserted together; if one player is not a participant, nothing is saved | `plays/queries.py` |

## Constraints in action

The SQL files also show the database rejecting bad data. Each attempt runs inside a savepoint, so the
demonstration continues after the expected error.

| Attempt | Rejected by | Kind |
|---|---|---|
| Register the same username twice | `UNIQUE (username)` | ![UNIQUE][c-unique] |
| Save a game with `max_players < min_players` | `CHECK games_players_range` | ![CHECK][c-check] |
| List the same game twice in one collection | `UNIQUE (user_id, game_id)` | ![UNIQUE][c-unique] |
| Delete a game that someone owns | `ON DELETE RESTRICT` | ![FK][c-fk] |
| Create an event larger than its venue | trigger `events_capacity_check` | ![TRIGGER][c-trigger] |
| Create an event that ends before it starts | `CHECK events_time_order` | ![CHECK][c-check] |
| Delete a venue that an event uses | `ON DELETE RESTRICT` | ![FK][c-fk] |
| Register the same user twice for an event | `PRIMARY KEY (event_id, user_id)` | ![PK][c-pk] |
| Mark attendance on a waitlisted registration | `CHECK event_registrations_attendance_confirmed` | ![CHECK][c-check] |
| Record a play that lasts 0 minutes | `CHECK (duration_minutes BETWEEN 1 AND 1440)` | ![CHECK][c-check] |
| Rate a game 7 out of 5 | `CHECK (rating BETWEEN 1 AND 5)` | ![CHECK][c-check] |

[c-unique]: https://img.shields.io/badge/UNIQUE-1971C2?style=flat-square
[c-check]: https://img.shields.io/badge/CHECK-0CA678?style=flat-square
[c-fk]: https://img.shields.io/badge/FOREIGN_KEY-F08C00?style=flat-square
[c-pk]: https://img.shields.io/badge/PRIMARY_KEY-9C36B5?style=flat-square
[c-trigger]: https://img.shields.io/badge/TRIGGER-E03131?style=flat-square
