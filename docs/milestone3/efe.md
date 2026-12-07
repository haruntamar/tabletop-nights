# Milestone 3 report: Efe Bekteş

Area: plays, results and reviews. Tables `play_sessions`, `play_results`, `game_reviews`.
Requirements FR-17 – FR-20, complex queries Q-08 and Q-09, plus the seed script (`db/seed.py`).

## Pages and routes

Blueprint `plays`, URL prefix `/plays`. Code: `app/plays/__init__.py` (routes), `app/plays/queries.py`
(all SQL), templates in `app/templates/plays/`.

| Method | URL | Access | What it does | Requirement |
|---|---|---|---|---|
| GET | `/plays/` | logged in | Personal dashboard: totals, upcoming and past events, plays / wins / win rate per game, recent plays, own reviews | FR-18 · Q-09 |
| GET | `/plays/events/<event_id>` | anyone | The plays of a game night, and **Record a play** for the host and the participants | FR-17 |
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

The pictures show the application with the sample data (`python db/seed.py`). They were taken on
7 December 2026 by the Screenshots workflow with `python scripts/screenshots.py`, which renders each page as
the logged-in member named in the table and photographs it with headless Chrome. Running the script again
replaces them.

| # | Page | What it shows | Requirement |
|---|---|---|---|
| 1 | `/plays/` as the most active player | Totals, upcoming and past events, plays / wins / win rate per game (Q-09), recent plays, own reviews | FR-18 |
| 2 | `/plays/events/<event_id>` as the host | The plays of a game night, with players, duration and winner, and **Record a play** | FR-17 |
| 3 | `/plays/events/<event_id>/new` after a tie without a chosen winner | The form with its message "Choose the winner."; what was typed is kept and nothing is saved | FR-17 |
| 4 | `/plays/<session_id>` | One play with scores and the **Winner** badge; **Edit** and **Delete** for the host | FR-17 |
| 5 | `/plays/games` | Most played games with average players and most wins (Q-08) | FR-19 |
| 6 | `/plays/games/<game_id>` as a player without a review | Statistics, recent plays and the review form | FR-19, FR-20 |
| 7 | The same page as admin | **Remove** next to every review | FR-20 |

**1. Dashboard**

![Dashboard of an active player](screenshots/01-dashboard.png)

**2. Plays of an event**

![Plays of a past event](screenshots/02-event-plays.png)

**3. Record a play: validation**

![Record a play form with a validation message](screenshots/03-record-play-validation.png)

**4. A saved play**

![A saved play with the winner badge](screenshots/04-play-detail.png)

**5. Most played games**

![Most played games](screenshots/05-most-played.png)

**6. Game statistics and review form**

![Game statistics with the review form](screenshots/06-game-statistics-review-form.png)

**7. Game statistics as admin**

![Game statistics as admin with the Remove buttons](screenshots/07-game-statistics-admin.png)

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

The plays part of the seed script now produces 539 play sessions and 1,945 results (promised: at least
500 play records, about 2,000 results), still with one command and a fixed random seed. The generated
data follows the application's rules: players are attendees of the event, the number of players is inside
the game's range, every session has exactly one winner, and reviews exist only for games the user played.

## Non-functional requirements I am responsible for

| Requirement | State |
|---|---|
| NFR-09: SQL in data-access modules | Done. The convention is written in `CONTRIBUTING.md`. Every blueprint keeps its SQL in its `queries.py` module, eight since 7 December (`main`, `auth`, `admin`, `catalog`, `collection`, `events`, `registrations`, `plays`) |
| NFR-10: test scenario per requirement | Done, 7 December. `docs/test-scenarios.md` has a scenario for every requirement in one format, all twenty written by their owners, and `tests/test_scenarios.py` runs all 34 SQL blocks of the file in CI, where every query a scenario starts from has to find a row (#36, closed) |
| NFR-10: seed size | Done, see above |

## AI usage

From [`docs/ai-usage/efe.md`](../ai-usage/efe.md), where the numbers are also split by day and explained in
detail.

| Week | Tool and models | Input tokens | Output tokens | Total |
|---|---|---:|---:|---:|
| 16 – 22 Nov 2026 | none recorded | – | – | – |
| 23 – 29 Nov 2026 | none recorded | – | – | – |
| 30 Nov – 6 Dec 2026 | Claude Code, Claude Fable 5.2 and Claude Opus 5.5 | 459,850,235 | 1,161,045 | 461,011,280 |
| 7 Dec 2026 | Claude Code, Claude Opus 5.5 | 150,303,681 | 466,841 | 150,770,522 |

| Model | Used (Istanbul time) | Messages | Total tokens | Share | Share of the output |
|---|---|---:|---:|---:|---:|
| Claude Fable 5.2 | 3 Dec 18:52 – 4 Dec 21:19 | 412 | 206,310,604 | 33.7 % | 36.1 % |
| Claude Opus 5.5 | 5 Dec 21:39 – 7 Dec 20:42 | 709 | 405,471,198 | 66.3 % | 63.9 % |

Of the input tokens, 601,918,705 are cache reads. The same conversation is read again at every step, so the
number measures the length of the session, not the amount of new text. The output tokens, the text the models
wrote, are the better measure of the work. The numbers are from the local session logs up to 7 December 2026,
20:42 Istanbul time, each message counted once, without one message of 6 December that was about another
repository. The local logs hold no session for this project before 3 December.

What the tool produced in my area: the plays blueprint with its queries module and templates, the sample
data (its size, game nights whose titles and hours fit them, members with popular names, the same data on
every day), the tests of the plays area, this report section, and the project documentation (README, the
pages in `docs/`, the glossary, the figures). In shared and other members' areas, always through pull
requests: the SQL convention and its application to the other blueprints, the test scenario file with drafts
for the other requirements, the citation file, the layout of the repository, the theme of the application
with its home page, the screenshot workflow, and the Milestone 3 report with the script that makes its
evidence (#80).

### My own part in this work

The tool wrote the code and the text. The direction, the order and the acceptance were mine.

- I had the work plan read first and the eight issues of my area done in one pass, each pushed as a pull
  request that the team reviewed, instead of committing to `main`.
- I postponed restyling the pages and put the documentation first: the README, the pages in `docs/`, the
  diagrams in one colour palette, and the rule that every picture must explain something.
- I asked for the citation file with the five ITU addresses, the contributions table, and the tidy-up of
  the repository root from 22 entries to 11 without deleting a file.
- For the parts that belong to other members (moving their SQL to `queries.py`, the test scenarios of
  FR-01 – FR-16) I chose to have drafts with marked placeholders prepared for them, so that their owners
  review and complete them instead of starting from nothing.
- The screenshots of my pages are taken from the seeded database, not drawn or mocked.
- I asked for a home page that shows the database at work instead of a plain landing page, and for the
  README to show the running application in real screenshots, taken by a workflow from the seeded database.
- After seeing those screenshots I asked for one name for each thing on every page, sentences without
  ornamental punctuation, squircle corners instead of circular ones, and sample data that reads like a real
  community (game nights whose titles fit their day and hour, members with popular names).
- When a test failed on #74, I had its cause found and fixed in the seed.
- I asked for this usage report per week, per day and per model, with an explanation of the numbers.
- I asked for every screenshot in the README (#76).
- I asked for the Milestone 3 document to be filled from the repository, with real output of PostgreSQL and
  Flask, and for #73 to be completed. When the accounts and game night pages were merged the same evening,
  the report was built again with them. I merged #80, checked the report in Word and closed #36.

Decisions inside the plays area that the tool proposed and I accepted by merging them.

| Decision | Why | Still to confirm |
|---|---|---|
| A participant is a member whose registration is confirmed and who is not marked as a no-show | Requiring `attended` would block recording until the attendance page exists | Ahmet's FR-16 scenario of 7 December keeps the same rule (step 6) |
| Any catalog game can be recorded; the games approved for the event are listed first | A group may play a game nobody offered beforehand | |
| Without a chosen winner, the single highest score wins; a tie asks for a choice | Fewer clicks in the usual case, no silent guess in a tie | |
| Only the recorder or the host can edit or delete a play, not an admin | As written in issue #31 | |

The questions I should be able to answer about my part are collected in
[efe-questions.md](efe-questions.md).
