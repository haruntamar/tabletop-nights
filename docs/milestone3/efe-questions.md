# Questions about my part: plays, results and reviews

Preparation for the TA meeting. Each answer points to the place in the code where it can be shown. Tables:
`play_sessions`, `play_results`, `game_reviews`. Code: `app/plays/queries.py` (SQL) and
`app/plays/__init__.py` (routes).

## The schema

<details>
<summary><b>Why three tables and not one?</b></summary>

A play has one game, one event and one start time, but several players. Putting the players in the same
row would repeat the play's data for every player. So `play_sessions` holds what is true once per play,
and `play_results` holds one row per player: an M:N relationship between sessions and users with the
attributes `score` and `is_winner`. `game_reviews` is a second M:N relationship, between users and games,
with `rating` and `comment`.

</details>

<details>
<summary><b>What are the primary keys, and what do they enforce?</b></summary>

- `play_sessions`: `session_id`, an identity column.
- `play_results`: (`session_id`, `user_id`). A player appears once per play.
- `game_reviews`: (`user_id`, `game_id`). One review per user and game. This key is also what
  `ON CONFLICT (user_id, game_id) DO UPDATE` uses to turn a second review into an edit.

</details>

<details>
<summary><b>What happens to plays when a user, an event or a game is deleted?</b></summary>

| Deleted | Effect on my tables | Rule |
|---|---|---|
| A user | His result rows and reviews are deleted; a play he recorded stays with `recorded_by = NULL` | `CASCADE` on `play_results.user_id` and `game_reviews.user_id`; `SET NULL` on `play_sessions.recorded_by` |
| An event | Its plays and their results are deleted | `CASCADE` on `play_sessions.event_id`, then on `play_results.session_id` |
| A game | Refused while a play of it exists; its reviews would be deleted | `RESTRICT` on `play_sessions.game_id`; `CASCADE` on `game_reviews.game_id` |

The play detail page shows "A deleted account" when `recorded_by` is `NULL`.

</details>

<details>
<summary><b>Which rules does the database enforce, and which does the application enforce?</b></summary>

Database: `duration_minutes BETWEEN 1 AND 1440`, `rating BETWEEN 1 AND 5`, the two composite primary keys,
`is_winner NOT NULL`, the foreign keys.

Application, inside the transaction that writes: players must be participants of the event; the number of
players must be inside the game's range; exactly one winner; only the recorder or the host edits; a review
only after playing. These span several rows or tables, so a CHECK constraint cannot express them.

</details>

## Recording a play (FR-17)

<details>
<summary><b>Walk through what happens when a play is saved.</b></summary>

`record_play()` in `app/plays/queries.py`, on one connection, with one commit at the end:

1. `GAME_PLAYER_RANGE_SQL` reads the game's `min_players` and `max_players`. If the number of chosen
   players is outside, a `PlayError` is raised.
2. `INSERT_SESSION_SQL` is `INSERT ... SELECT ... FROM events WHERE ...`. The `WHERE` holds the rules:
   the event is scheduled, has started, and the user is its host or a participant. If they do not hold,
   the `SELECT` returns nothing, nothing is inserted, and `RETURNING session_id` gives no row.
3. `INSERT_RESULTS_SQL` inserts one row per player from two arrays with `unnest`, joined to
   `event_registrations`. Only participants survive the join.
4. If fewer rows were inserted than players were chosen, someone was not a participant: `PlayError`.
5. `db.commit()`. Any exception before it runs `db.rollback()`, so the session row of step 2 is gone too.

</details>

<details>
<summary><b>Why is this one transaction?</b></summary>

A play without results, or results without a play, would be wrong data: the statistics count sessions and
results separately. With one transaction, a failure in step 3 or 4 also undoes step 2. The test
`test_play_rules` checks this: after a refused player, no session row with the test note exists.

</details>

<details>
<summary><b>Why <code>INSERT ... SELECT</code> instead of checking first and then inserting?</b></summary>

Check-then-insert are two statements, and the data can change between them. With the rule in the `WHERE`
clause of the insert, checking and writing are one statement. The same idea is used for reviews (`EXISTS`
in the insert) and for the results (the join).

</details>

<details>
<summary><b>How does the edit work?</b></summary>

`update_play()`: `UPDATE play_sessions ... WHERE session_id = ... AND (recorded_by = user OR the user hosts
the event) RETURNING event_id`; if no row comes back, the user may not edit. Then `DELETE` of all results
of the session and the same `INSERT` as for a new play. Replacing the rows is simpler and safer than
working out which players were added, removed or changed, and it is one transaction.

</details>

<details>
<summary><b>Could SQL injection happen here?</b></summary>

No value from the user is ever part of the SQL text. Every statement is a constant with `%s` or
`%(name)s` placeholders, and psycopg2 sends the values separately. The one f-string in the file inserts
`PARTICIPANT_CONDITION`, a fixed fragment written in the code, not user input.

</details>

## The two complex queries

<details>
<summary><b>Explain Q-08 step by step.</b></summary>

Four CTEs (`GAME_STATS_SQL`):

1. `session_size`: players per session (`COUNT(*) ... GROUP BY session_id`).
2. `game_stats`: per game, how often it was played and the average of `session_size`.
3. `wins`: per game and user, `SUM(CASE WHEN is_winner THEN 1 ELSE 0 END)`.
4. `ranked`: `RANK() OVER (PARTITION BY game_id ORDER BY wins DESC)`.

The final query joins `game_stats` with the ranks 1 to 3 and puts the names into one string with
`string_agg`. `game_id = NULL` returns all games for the list page, with `COUNT(*) OVER ()` for the total
number of rows; a `game_id` returns the one game.

</details>

<details>
<summary><b>Why <code>RANK()</code> and not <code>ROW_NUMBER()</code> or <code>LIMIT 3</code>?</b></summary>

`LIMIT 3` would limit the whole result, not three per game; a window function restarts for every game
(`PARTITION BY game_id`). `ROW_NUMBER()` would break a tie arbitrarily and drop a player who has as many
wins as the third. `RANK()` gives equal wins the same place, so more than three names can appear, as on
the Wingspan page in the screenshots.

</details>

<details>
<summary><b>Why is the average number of players computed through a CTE?</b></summary>

The average must be over sessions. Joining `play_sessions` with `play_results` directly gives one row per
player, and an average over those rows would count large sessions more often. So the players are counted
per session first, and the average is taken over that.

</details>

<details>
<summary><b>Explain Q-09. Can it divide by zero?</b></summary>

`play_results ⋈ play_sessions ⋈ games` for one user, `GROUP BY` game: plays is `COUNT(*)`, wins is the
conditional sum, the win rate is wins / plays × 100 rounded to one decimal. It cannot divide by zero: a
game only forms a group if the user has at least one result row for it. The overall win rate at the top of
the dashboard is computed in Python and shows "–" for a user without plays.

</details>

## Reviews (FR-20)

<details>
<summary><b>How is "only after playing" enforced?</b></summary>

`SAVE_REVIEW_SQL`: `INSERT ... SELECT ... WHERE EXISTS (a play_results row of this user in a session of
this game) ON CONFLICT (user_id, game_id) DO UPDATE ...`. Without a play the `SELECT` is empty and nothing
is written; the function returns `False` and the page says so. The form is also hidden for such a user,
but the insert is the rule.

</details>

## The seed script and the tests

<details>
<summary><b>How do you know the sample data is consistent?</b></summary>

The plays are generated from what was generated before: players are drawn from the attendees of the
event, the game from the games approved for it, the number of players from the game's range, and one
player is the winner (the highest score when there are scores). Reviews are drawn from the (user, game)
pairs that have a play. A test checks at least 500 sessions, at least 1,800 results and exactly one winner
in every session.

</details>

<details>
<summary><b>Why a fixed random seed?</b></summary>

`random.Random(302)` and `Faker.seed(302)`: everyone gets the same data, so a number in the report or a
row in a test scenario means the same on every computer, and CI is repeatable.

</details>

<details>
<summary><b>What do the tests of the plays area cover?</b></summary>

`tests/test_plays.py`, against the seeded PostgreSQL: record → edit → delete with the rows checked in the
database; a non-participant cannot record, edit or delete; a tie is refused; a player who is not a
participant rolls the whole transaction back; too many players for the game; reviews (never played, write,
edit, admin removal, own delete); the seed size; and that the report's seven pages render.
`tests/test_scenarios.py` runs the SQL of the test scenarios.

</details>

## What I would do differently

- The event page with the plays is my own page; it should become a section of the event detail page when
  that exists (issue #22 – #25).
- `app/db.py` sets the time zone inside the request's first transaction, so a rollback also undoes it and
  the error page shows times in the server's zone. It is a shared file; the fix is one commit after
  `SET TIME ZONE` (reported in pull request #47).
- "Participant" is a confirmed registration that is not a no-show. When attendance is marked on a page
  (FR-16), the rule can become "attended".
