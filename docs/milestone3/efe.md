# Milestone 3 report: Efe Bekteş

Area: plays, results and reviews. Tables `play_sessions`, `play_results`, `game_reviews`.
Requirements FR-17 – FR-20, complex queries Q-08 and Q-09, plus the seed script (`db/seed.py`).

## Pages and routes

Blueprint `plays`, URL prefix `/plays`. Code: `app/plays/__init__.py` (routes), `app/plays/queries.py`
(all SQL), templates in `app/templates/plays/`.

| Method | URL | Access | What it does | Requirement |
|---|---|---|---|---|
| GET | `/plays/` | logged in | Personal dashboard: totals, upcoming and past events, plays / wins / win rate per game, recent plays, own reviews | FR-18 · Q-09 |
| GET | `/plays/events/<event_id>` | anyone | Games played at an event; **Record a play** for the host and participants | FR-17 |
| GET, POST | `/plays/events/<event_id>/new` | host or participant | Record a play: game, start, duration, notes, players with scores, winner | FR-17 |
| GET | `/plays/<session_id>` | anyone | One play with its players, scores and winner | FR-17 |
| GET, POST | `/plays/<session_id>/edit` | recorder or host | Edit the play and replace its results | FR-17 |
| POST | `/plays/<session_id>/delete` | recorder or host | Delete the play; its results are deleted with it | FR-17 |
| GET | `/plays/games` | anyone | Most played games, 20 per page | FR-19 · Q-08 |
| GET | `/plays/games/<game_id>` | anyone | Statistics of one game, its recent plays and its reviews | FR-19 · Q-08, FR-20 |
| POST | `/plays/games/<game_id>/review` | logged in, has played the game | Write or update the own review | FR-20 |
| POST | `/plays/games/<game_id>/review/delete` | logged in | Delete the own review | FR-20 |
| POST | `/plays/games/<game_id>/reviews/<user_id>/delete` | admin | Remove any review | FR-20 |

## Screenshots

To be added before submission (taken from the running application with the sample data):

1. Dashboard of an active player (`/plays/`)
2. Plays of a past event (`/plays/events/<event_id>`)
3. Record a play form with a validation message
4. A saved play with the winner badge (`/plays/<session_id>`)
5. Most played games (`/plays/games`)
6. Game statistics with the review form (`/plays/games/<game_id>`)
7. The same page as admin, with the **Remove** buttons

## SQL and transactions

All statements are in `app/plays/queries.py` as named constants; the routes contain no SQL. The same
statements run in `psql` from `db/sql/efe_plays.sql`.

### Record a played game (FR-17): one transaction

`record_play()` runs three steps on one connection and commits once. Any error rolls everything back.

1. `GAME_PLAYER_RANGE_SQL` reads the game's player range; the number of chosen players must be inside it.
2. `INSERT_SESSION_SQL` is an `INSERT ... SELECT ... FROM events` with the rules in its `WHERE` clause:
   the event is scheduled, has started, and the recording user is its host or a participant. If the rules
   do not hold, no row is inserted and the function stops. `RETURNING session_id` gives the new key.
3. `INSERT_RESULTS_SQL` inserts one `play_results` row per player from two arrays with `unnest`, joined to
   `event_registrations`. The join keeps only participants of the event, so comparing the row count with
   the number of chosen players shows whether every player was allowed. If not, the session row is
   rolled back too.

A participant is a user with a confirmed registration who was not marked as a no-show. The winner is the
chosen player; if none is chosen and every player has a score, the single highest score wins.

Edit (`update_play()`) is also one transaction: `UPDATE play_sessions` (only if the user recorded the play
or hosts the event), `DELETE` of the old results, `INSERT` of the new ones. Delete is one statement;
`ON DELETE CASCADE` on `play_results.session_id` removes the results.

### Reviews (FR-20)

`SAVE_REVIEW_SQL` is `INSERT ... SELECT ... WHERE EXISTS (a play result of this user for this game)
ON CONFLICT (user_id, game_id) DO UPDATE`. The `EXISTS` makes the rule "only after playing" part of the
write itself, and the primary key (user, game) together with `ON CONFLICT` turns a second review into an
update, so there is always at most one review per user and game. The `CHECK (rating BETWEEN 1 AND 5)`
constraint is the last line of defence behind the form check. Admins use the same `DELETE` with the
review's user id.

### Q-08: game statistics and most played games (FR-19)

Four CTEs: players per session, then times played and average players per game, then wins per
(game, user), then `RANK() OVER (PARTITION BY game_id ORDER BY wins DESC)`. The final query keeps ranks 1
to 3 and joins the names with `string_agg`. One statement serves both pages: with `game_id = NULL` it
returns every played game for the list (with `COUNT(*) OVER ()` for paging), with a `game_id` it returns
the row of one game.

### Q-09: personal play history (FR-18)

`play_results ⋈ play_sessions ⋈ games`, grouped by game: `COUNT(*)` plays,
`SUM(CASE WHEN is_winner THEN 1 ELSE 0 END)` wins and the win rate rounded to one decimal, most played
first. The dashboard adds whether the user has already reviewed the game (`EXISTS`).

### Sample data (`db/seed.py`)

The plays part of the seed script now produces 558 play sessions and 2,094 results (promised: at least
500 play records, about 2,000 results), still with one command and a fixed random seed. The generated
data follows the application's rules: players are attendees of the event, the number of players is inside
the game's range, every session has exactly one winner, and reviews exist only for games the user played.

## Non-functional requirements I am responsible for

| Requirement | State |
|---|---|
| NFR-09: SQL in data-access modules | Convention written in `CONTRIBUTING.md`; `app/plays/queries.py` follows it. The other blueprints are moved by their owners |
| NFR-10: test scenario per requirement | `docs/test-scenarios.md` has the format and the scenarios for FR-17 – FR-20; the other owners add theirs |
| NFR-10: seed size | Done, see above |

## AI usage

From `docs/ai-usage/efe.md`. To be completed with the token numbers of the local logs before submission.
