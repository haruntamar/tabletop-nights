# 🔎 SQL queries

Every statement in this project is written by hand and run through psycopg2 with parameters. Each member
has one file in [`sql/`](../sql) with the CRUD operations of his tables and his complex queries. The files
run in `psql` from top to bottom, and write operations are wrapped in `BEGIN ... ROLLBACK`, so running a
file never changes the data.

```bash
docker exec -i tabletop_db psql -U tabletop -d tabletop < sql/efe_plays.sql
```

## Complex queries

| Query | What it answers | SQL techniques | Owner | File |
|---|---|---|---|---|
| **Q-01** | Admin user overview: events hosted, attended, no-shows and no-show rate for every user | `LEFT JOIN` to pre-aggregated subqueries, `COUNT(*) FILTER`, `NULLIF`, paging | Harun | [`harun_accounts.sql`](../sql/harun_accounts.sql) |
| **Q-02** | Monthly activity report: new users, events created, plays recorded, average confirmed participants | four CTEs, `date_trunc`, `FULL OUTER JOIN ... USING` | Harun | [`harun_accounts.sql`](../sql/harun_accounts.sql) |
| **Q-03** | Catalog search with optional filters, owner count and average rating | optional filters (`NULL` switches a condition off), aggregated subqueries, `EXISTS`, `COUNT(*) OVER ()` for the page total | Osman | [`osman_catalog.sql`](../sql/osman_catalog.sql) |
| **Q-04** | Upcoming events with free seats, filtered by district, level or planned game | computed seats, aggregated subquery, correlated `EXISTS` | Muhammet | [`muhammet_events.sql`](../sql/muhammet_events.sql) |
| **Q-05** | Venue popularity: events held and average fill rate in the last 90 days | `GROUP BY` / `HAVING`, interval arithmetic, ratio of aggregates | Muhammet | [`muhammet_events.sql`](../sql/muhammet_events.sql) |
| **Q-06** | Waitlist of an event with each user's position | window function `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY registered_at)` | Ahmet | [`ahmet_registrations.sql`](../sql/ahmet_registrations.sql) |
| **Q-07** | Reliability of an event's participants: past attendance and no-shows at other events | self-join on `event_registrations`, `COUNT ... FILTER` | Ahmet | [`ahmet_registrations.sql`](../sql/ahmet_registrations.sql) |
| **Q-08** | Game statistics: times played, average players, top 3 winners per game | four CTEs, `RANK() OVER (PARTITION BY game_id)`, `string_agg` | Efe | [`efe_plays.sql`](../sql/efe_plays.sql) |
| **Q-09** | Personal play history: plays, wins and win rate per game | three-table join, conditional aggregation | Efe | [`efe_plays.sql`](../sql/efe_plays.sql) |

### Example: Q-06, waitlist positions

The position is computed when it is needed and never stored, so it stays correct after any cancellation.

```sql
SELECT r.event_id, p.display_name, r.status, r.registered_at,
       ROW_NUMBER() OVER (PARTITION BY r.event_id ORDER BY r.registered_at) AS waitlist_position
FROM event_registrations r
JOIN user_profiles p ON p.user_id = r.user_id
WHERE r.event_id = %s AND r.status = 'waitlisted'
ORDER BY waitlist_position;
```

## Functional requirements

Where the SQL of each requirement lives. The complete wording of FR-01 – FR-20 is in the
[Milestone 1 proposal](milestones/milestone1.pdf).

| FR | Feature | Tables written | File | Page |
|---|---|---|---|---|
| FR-01 | Register: account and profile in one transaction | users, user_profiles | `harun_accounts.sql` | 🚧 |
| FR-02 | Log in, reject suspended accounts, record the login time | users | `harun_accounts.sql` | 🚧 |
| FR-03 | View and edit profile, change password, delete own account | users, user_profiles | `harun_accounts.sql` | 🚧 |
| FR-04 | Admin: suspend or re-activate a user, change role, reports (Q-01, Q-02) | users | `harun_accounts.sql` | 🚧 |
| FR-05 | Browse and search the game catalog (Q-03) | | `osman_catalog.sql` | ✅ `/games/` |
| FR-06 | Admin: create, edit and delete games with their categories | games, game_categories, categories | `osman_catalog.sql` | ✅ `/games/new` |
| FR-07 | Manage the personal collection | collection_items | `osman_catalog.sql` | ✅ `/collection/` |
| FR-08 | See the owners of a game | | `osman_catalog.sql` | ✅ `/games/<id>` |
| FR-09 | Venues: create, read, update, delete | venues | `muhammet_events.sql` | 🚧 |
| FR-10 | Create an event with the host's registration in one transaction | events, event_registrations | `muhammet_events.sql` | 🚧 |
| FR-11 | Edit, cancel or delete an event | events | `muhammet_events.sql` | 🚧 |
| FR-12 | Find upcoming events with free seats (Q-04, Q-05) | | `muhammet_events.sql` | 🚧 |
| FR-13 | Offer a game for an event, host approves it | event_games | `ahmet_registrations.sql` | 🚧 |
| FR-14 | Register for an event, with waitlist when it is full | event_registrations | `ahmet_registrations.sql` | 🚧 |
| FR-15 | Cancel a registration and promote the first waitlisted user (Q-06) | event_registrations | `ahmet_registrations.sql` | 🚧 |
| FR-16 | Host: remove a participant, mark attendance (Q-07) | event_registrations | `ahmet_registrations.sql` | 🚧 |
| FR-17 | Record a played game with players and scores in one transaction | play_sessions, play_results | `efe_plays.sql` | 🚧 |
| FR-18 | Personal event and play history (Q-09) | | `efe_plays.sql` | 🚧 |
| FR-19 | Game statistics and most played games (Q-08) | | `efe_plays.sql` | 🚧 |
| FR-20 | Review a game you have played | game_reviews | `efe_plays.sql` | 🚧 |

## Transactions worth reading

| Operation | Why it needs a transaction | File |
|---|---|---|
| Register a user (FR-01) | The `users` row and its `user_profiles` row must both exist or neither | `harun_accounts.sql` |
| Save a game (FR-06) | The game row and its category links change together | `osman_catalog.sql` |
| Create an event (FR-10) | The event and the host's confirmed registration are inserted together | `muhammet_events.sql` |
| Register for an event (FR-14) | The event row is locked with `FOR UPDATE`, seats are counted, then the registration is inserted as `confirmed` or `waitlisted` | `ahmet_registrations.sql` |
| Cancel a registration (FR-15) | The cancellation and the promotion of the first waitlisted user happen together | `ahmet_registrations.sql` |
| Record a play (FR-17) | The session and one result row per player are inserted together | `efe_plays.sql` |

### Example: FR-14, registering without overbooking

```sql
BEGIN;
SELECT event_id, max_players FROM events WHERE event_id = %(event)s FOR UPDATE;

INSERT INTO event_registrations (event_id, user_id, status)
SELECT e.event_id, %(user)s,
       CASE WHEN (SELECT COUNT(*) FROM event_registrations r
                  WHERE r.event_id = e.event_id AND r.status = 'confirmed') < e.max_players
            THEN 'confirmed' ELSE 'waitlisted' END
FROM events e
WHERE e.event_id = %(event)s AND e.status = 'scheduled' AND e.start_time > now()
ON CONFLICT (event_id, user_id) DO UPDATE
    SET status = EXCLUDED.status, registered_at = now(), updated_at = now(), attendance = NULL
    WHERE event_registrations.status = 'cancelled'
RETURNING event_id, user_id, status;
COMMIT;
```

The row lock makes concurrent registrations for the same event wait for each other, so the count they see
is always current. `ON CONFLICT` lets a user who cancelled earlier register again.

## Constraints in action

The SQL files also show the database rejecting bad data. Each of these is demonstrated inside a savepoint:

| Attempt | Rejected by |
|---|---|
| Register the same username twice | `UNIQUE (username)` |
| Save a game with `max_players < min_players` | `CHECK games_players_range` |
| List the same game twice in one collection | `UNIQUE (user_id, game_id)` |
| Delete a game that someone owns | `ON DELETE RESTRICT` |
| Create an event larger than its venue | trigger `events_capacity_check` |
| Create an event that ends before it starts | `CHECK events_time_order` |
| Delete a venue that an event uses | `ON DELETE RESTRICT` |
| Register the same user twice for an event | `PRIMARY KEY (event_id, user_id)` |
| Mark attendance on a waitlisted registration | `CHECK event_registrations_attendance_confirmed` |
| Record a play that lasts 0 minutes | `CHECK (duration_minutes BETWEEN 1 AND 1440)` |
| Rate a game 7 out of 5 | `CHECK (rating BETWEEN 1 AND 5)` |
