# Test scenarios

One manual scenario for every functional requirement (FR-01 – FR-20), as promised in NFR-10. Each member
writes the scenarios of his own requirements; Efe Bekteş collects and checks the file.

All scenarios start from the sample data: run `python db/seed.py`, then `python -m app`, and open
<http://127.0.0.1:5000>. Test accounts: `admin` / `admin123` (admin), `demo` / `demo123` (user); every
generated user has the password `password123`.

A scenario passes when every expected result is seen. Run `python db/seed.py` again before repeating the
scenarios, because they change data.

## Status

| FR | Feature | Owner | Scenario |
|---|---|---|---|
| FR-01 | Register an account | Harun Yahya Tamar | to be written |
| FR-02 | Log in and log out | Harun Yahya Tamar | to be written |
| FR-03 | Profile, password, delete own account | Harun Yahya Tamar | to be written |
| FR-04 | Admin user management | Harun Yahya Tamar | to be written |
| FR-05 | Browse and search the catalog | Osman Nurullah Okutan | to be written |
| FR-06 | Admin game and category management | Osman Nurullah Okutan | to be written |
| FR-07 | Manage the personal collection | Osman Nurullah Okutan | to be written |
| FR-08 | Owners of a game | Osman Nurullah Okutan | to be written |
| FR-09 | Venues | Muhammet Böler | to be written |
| FR-10 | Create an event | Muhammet Böler | to be written |
| FR-11 | Edit, cancel and delete an event | Muhammet Böler | to be written |
| FR-12 | Upcoming events with filters | Muhammet Böler | to be written |
| FR-13 | Games for an event | Ahmet Arif Akçay | to be written |
| FR-14 | Register for an event with waitlist | Ahmet Arif Akçay | to be written |
| FR-15 | Cancel a registration, promote the waitlist | Ahmet Arif Akçay | to be written |
| FR-16 | Participant list, removal, attendance | Ahmet Arif Akçay | to be written |
| FR-17 | Record, edit and delete a played game | Efe Bekteş | [written](#fr-17-record-edit-and-delete-a-played-game) |
| FR-18 | Personal dashboard | Efe Bekteş | [written](#fr-18-personal-dashboard) |
| FR-19 | Game statistics and most played games | Efe Bekteş | [written](#fr-19-game-statistics-and-most-played-games) |
| FR-20 | Reviews | Efe Bekteş | [written](#fr-20-reviews) |

## How to write a scenario

Use the same four parts for every requirement, so the file reads the same from top to bottom:

- **Start:** who is logged in and which data is needed. Give a SQL query when the tester has to find a row.
- **Steps:** numbered actions in the browser.
- **Expected:** what the tester sees after each important step.
- **Rules to try:** inputs that must be refused, with the message that appears.

---

## Accounts and admin (Harun Yahya Tamar)

### FR-01 Register an account

To be written by the owner.

### FR-02 Log in and log out

To be written by the owner.

### FR-03 Profile, password, delete own account

To be written by the owner.

### FR-04 Admin user management

To be written by the owner.

## Catalog and collections (Osman Nurullah Okutan)

### FR-05 Browse and search the catalog

To be written by the owner.

### FR-06 Admin game and category management

To be written by the owner.

### FR-07 Manage the personal collection

To be written by the owner.

### FR-08 Owners of a game

To be written by the owner.

## Venues and events (Muhammet Böler)

### FR-09 Venues

To be written by the owner.

### FR-10 Create an event

To be written by the owner.

### FR-11 Edit, cancel and delete an event

To be written by the owner.

### FR-12 Upcoming events with filters

To be written by the owner.

## Registrations and event games (Ahmet Arif Akçay)

### FR-13 Games for an event

To be written by the owner.

### FR-14 Register for an event with waitlist

To be written by the owner.

### FR-15 Cancel a registration, promote the waitlist

To be written by the owner.

### FR-16 Participant list, removal, attendance

To be written by the owner.

## Plays and reviews (Efe Bekteş)

The four scenarios below use one past event. Find it once and keep the three values:

```sql
-- A past event with at least 3 participants, its host and a planned game that fits 3 players.
SELECT e.event_id, hu.username AS host_username, g.name AS game
FROM events e
JOIN users hu            ON hu.user_id = e.host_id AND hu.is_active
JOIN event_games eg      ON eg.event_id = e.event_id AND eg.status = 'approved'
JOIN collection_items ci ON ci.item_id = eg.item_id
JOIN games g             ON g.game_id = ci.game_id
WHERE e.start_time < now() AND e.status = 'scheduled'
  AND g.min_players <= 3 AND g.max_players >= 3
  AND (SELECT COUNT(*) FROM event_registrations r
       WHERE r.event_id = e.event_id AND r.status = 'confirmed'
         AND r.attendance IS DISTINCT FROM 'no_show') >= 3
ORDER BY e.start_time DESC
LIMIT 1;
```

Below, `<event_id>`, `<host>` and `<game>` are the values of this row.

### FR-17 Record, edit and delete a played game

**Start:** logged in as `<host>`.

**Steps and expected results**

1. Open `/plays/events/<event_id>`. The page shows the event and the games already played there, and the
   button **Record a play**.
2. Click **Record a play**. The game list starts with the group "Planned for this event", and the player
   table lists only the participants of this event.
3. Choose `<game>`, tick three players, enter the scores 30, 20 and 10, enter 45 minutes and the note
   "Test play", leave the winner empty, and click **Save**.
   Expected: the message "Play recorded." and the play page, where the player with 30 points has the
   badge **Winner** and "Recorded by" shows the host.
4. Check the database: one session row and three result rows, exactly one of them a winner.
   ```sql
   SELECT ps.session_id, ps.duration_minutes, COUNT(*) AS players,
          COUNT(*) FILTER (WHERE pr.is_winner) AS winners
   FROM play_sessions ps JOIN play_results pr ON pr.session_id = ps.session_id
   WHERE ps.notes = 'Test play'
   GROUP BY ps.session_id;
   ```
5. Click **Edit**. The form shows the saved game, players, scores and winner. Untick one player, change
   the duration to 50 and choose the other remaining player as the winner. Click **Save**.
   Expected: "Play updated.", two players in the results, the chosen player is the winner, 50 minutes.
6. Click **Delete** and confirm. Expected: "Play deleted." and the event page without the play. The query
   of step 4 returns no row, so the result rows were deleted with the session.

**Rules to try** (each one shows a red message and saves nothing)

| Input | Message |
|---|---|
| No player ticked | Choose at least one player. |
| Two players with the same top score and no winner chosen | Choose the winner. |
| A winner who is not ticked as a player | The winner must be one of the players. |
| One player for a game that needs at least two | *game* is played by *n* to *m* players; 1 were chosen. |
| Duration 0 or 2000 | The duration must be between 1 and 1440 minutes. |

**Access to try**

- Log out and open `/plays/events/<event_id>/new`: the login page opens.
- Log in as a user who was not at the event (for example `admin`, if he is not a participant) and open
  the event page: there is no **Record a play** button, and `/plays/events/<event_id>/new` sends him back
  with a warning.
- As the same user, open a play of the event: there are no **Edit** and **Delete** buttons, and
  `/plays/<session_id>/edit` answers 403.
- Open `/plays/events/<id>` of an upcoming event as its host: the page says the event has not started and
  has no **Record a play** button.

### FR-18 Personal dashboard

**Start:** logged in as the most active player who can log in (suspended accounts cannot):

```sql
SELECT u.username, COUNT(*) AS plays
FROM play_results pr JOIN users u ON u.user_id = pr.user_id
WHERE u.is_active
GROUP BY u.username ORDER BY plays DESC LIMIT 1;
```

**Steps and expected results**

1. Click **Dashboard** in the navigation bar (`/plays/`).
2. The four numbers at the top show games played, wins, win rate and different games. "Games played"
   equals the `plays` value of the query above.
3. **Upcoming events** lists the scheduled future events where the user is confirmed or waitlisted, with
   the status as a badge and **Host** on his own events.
4. **Past events** lists the last 10 events he was confirmed for, with his attendance and the number of
   plays (his own / all).
5. **My games** has one row per game with plays, wins and win rate, most played first. Compare one row
   with Q-09 in `db/sql/efe_plays.sql`: the numbers are the same.
6. A game without a review has the button **Review**; a reviewed game shows "Reviewed".

**Rules to try**

- Log out and open `/plays/`: the login page opens.
- A user without any play sees 0 in the numbers, "–" as the win rate and the empty messages in the tables.
  In the sample data every user has played, so register a new account (FR-01) to see this.

### FR-19 Game statistics and most played games

**Start:** nobody needs to be logged in.

**Steps and expected results**

1. Open `/plays/games`. The list shows the played games with times played, average players, top winners
   and last played, most played first, 20 per page, with **Next** and **Previous**.
2. Compare the first rows with Q-08 in `db/sql/efe_plays.sql`: same games, same numbers, same winners.
3. Click the first game. The statistics page shows the same times played, average players and at most
   three places of top winners with their number of wins, the recent plays of the game and its reviews.
4. Click a date under **Recent plays**: the play page with its players and scores opens.
5. Open the statistics page of a game that was never played
   (`SELECT game_id FROM games g WHERE NOT EXISTS (SELECT 1 FROM play_sessions ps WHERE ps.game_id =
   g.game_id) LIMIT 1;`, then `/plays/games/<game_id>`): the page says the game has not been played yet.

**Rules to try**

- `/plays/games?page=999` shows the empty message, not an error.
- `/plays/games/999999` answers 404.

### FR-20 Reviews

**Start:** a user who has played a game but not reviewed it:

```sql
SELECT u.username, g.game_id, g.name
FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN games g ON g.game_id = ps.game_id
JOIN users u ON u.user_id = pr.user_id AND u.is_active
WHERE NOT EXISTS (SELECT 1 FROM game_reviews gr
                  WHERE gr.user_id = pr.user_id AND gr.game_id = ps.game_id)
LIMIT 1;
```

**Steps and expected results**

1. Log in as this user and open `/plays/games/<game_id>`. Under **Reviews** there is a form with a rating
   and a comment.
2. Choose 4 / 5, write "Test review" and click **Save my review**. Expected: "Review saved.", the review
   is in the list with the user's name, and the average in the heading has changed.
3. Change the rating to 2 and click **Update my review**. Expected: "Review saved." and still one review
   of this user in the list, now with 2 / 5.
   ```sql
   SELECT COUNT(*) FROM game_reviews gr JOIN users u ON u.user_id = gr.user_id
   WHERE u.username = '<username>' AND gr.game_id = <game_id>;   -- 1
   ```
4. Click **Delete my review** and confirm. Expected: "Review deleted." and the review is gone.
5. Save a review again, log out and log in as `admin`. Open the same page: every review has the button
   **Remove**. Remove the test review. Expected: "Review removed."

**Rules to try**

- Log in as a user who never played the game and open its statistics page: there is no form, only the
  text "You can review this game after you have played it at an event."
- Log out and open the page: the text asks to log in, and the reviews are still readable.
- As a normal user, the reviews of other users have no **Remove** button.
