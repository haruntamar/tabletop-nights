# Test scenarios

One manual scenario for every functional requirement (FR-01 – FR-20), as promised in NFR-10. Each member
owns the scenarios of his own requirements; Efe Bekteş collects and checks the file.

All scenarios start from the sample data: run `python db/seed.py`, then `python -m app`, and open
<http://127.0.0.1:5000>. Test accounts: `admin` / `admin123` (admin), `demo` / `demo123` (user); every
generated user has the password `password123`.

A scenario passes when every expected result is seen. Run `python db/seed.py` again before repeating the
scenarios, because they change data.

> [!IMPORTANT]
> **How to read the drafts.** FR-01 – FR-08 and FR-17 – FR-20 are finished and checked by their owners.
> FR-09 – FR-16 are drafts for pages that do
> not exist yet: the starting data, the SQL checks and the database rules are real, but
>
> - **⟦?⟧** marks an assumed URL, button label or message. Replace it with the real one.
> - **`TODO(name)`** marks a decision or a missing step for that owner (`harun`, `osman`, `muhammet`,
>   `ahmet`). Search the file for `TODO(` to find every one.
>
> Owners, or the AI tools they work with: complete your own sections in the pull request that builds the
> page, remove the markers and the warning box, and change your rows in the status table to "written".

## Status

| FR | Feature | Owner | Scenario |
|---|---|---|---|
| FR-01 | Register an account | Harun Yahya Tamar | [written](#fr-01-register-an-account) |
| FR-02 | Log in and log out | Harun Yahya Tamar | [written](#fr-02-log-in-and-log-out) |
| FR-03 | Profile, password, delete own account | Harun Yahya Tamar | [written](#fr-03-profile-password-delete-own-account) |
| FR-04 | Admin user management | Harun Yahya Tamar | [written](#fr-04-admin-user-management) |
| FR-05 | Browse and search the catalog | Osman Nurullah Okutan | written |
| FR-06 | Admin game and category management | Osman Nurullah Okutan | written |
| FR-07 | Manage the personal collection | Osman Nurullah Okutan | written |
| FR-08 | Owners of a game | Osman Nurullah Okutan | written |
| FR-09 | Venues | Muhammet Böler | [written](#fr-09-venues) |
| FR-10 | Create an event | Muhammet Böler | [written](#fr-10-create-an-event) |
| FR-11 | Edit, cancel and delete an event | Muhammet Böler | [written](#fr-11-edit-cancel-and-delete-an-event) |
| FR-12 | Upcoming events with filters | Muhammet Böler | [written](#fr-12-upcoming-events-with-filters) |
<<<<<<< HEAD
| FR-13 | Games for an event | Ahmet Arif Akçay | draft with placeholders ⟦?⟧, owner to complete |
| FR-14 | Register for an event with waitlist | Ahmet Arif Akçay | draft with placeholders ⟦?⟧, owner to complete |
| FR-15 | Cancel a registration, promote the waitlist | Ahmet Arif Akçay | draft with placeholders ⟦?⟧, owner to complete |
| FR-16 | Participant list, removal, attendance | Ahmet Arif Akçay | draft with placeholders ⟦?⟧, owner to complete |
=======
| FR-13 | Games for an event                          | Ahmet Arif Akçay      | [written](#fr-13-games-for-an-event)                    |
| FR-14 | Register for an event with waitlist         | Ahmet Arif Akçay      | [written](#fr-14-register-for-an-event-with-waitlist)   |
| FR-15 | Cancel a registration, promote the waitlist | Ahmet Arif Akçay      | [written](#fr-15-cancel-a-registration-promote-the-waitlist) |
| FR-16 | Participant list, removal, attendance       | Ahmet Arif Akçay      | [written](#fr-16-participant-list-removal-attendance)   |
>>>>>>> part/registrations-ahmet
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

**Start:** logged out. Choose a username and an e-mail that do not exist yet, for example `test_oyuncu` and
`Test.Oyuncu@Example.com`.

**Steps and expected results**

1. Click **Register** in the navigation bar (`/auth/register`).
2. Enter username `test_oyuncu`, e-mail `Test.Oyuncu@Example.com`, password `secret123`, display name
   "Test Oyuncu", city "İstanbul", district "Kadıköy" and experience level "Beginner", then click **Register**.
   Expected: flash message "Account created. Welcome!", redirected to `/`, and the navigation bar shows
   "Test Oyuncu" and **Log out**.
3. Check the database: one account with a lower-case e-mail, a Werkzeug `scrypt:` password hash (not the
   plain password), and exactly one profile.
   ```sql
   SELECT u.username, u.email, u.role, u.is_active, left(u.password_hash, 7) AS hash_start,
          p.display_name, p.district, p.experience_level
   FROM users u JOIN user_profiles p ON p.user_id = u.user_id
   WHERE u.username = 'test_oyuncu';
   -- email = test.oyuncu@example.com, role = user, is_active = t, one row
   ```

**Rules to try** (nothing is saved; in each case the query above still returns at most one row)

| Input | Refused by | Message |
|---|---|---|
| The same username again | `UNIQUE (username)` | "This username is taken." under Username |
| The same e-mail again, in any letter case | `UNIQUE (email)` and `CHECK (email = lower(email))` | "This e-mail is already registered." under E-mail |
| A username with two characters (e.g. `ab`) | Form validation & `CHECK (char_length(username) >= 3)` | "Username must be between 3 and 30 characters." under Username |
| An empty display name | Form validation & `NOT NULL` on `user_profiles.display_name` | "Display name is required." under Display name |

**The transaction:** if the profile cannot be inserted, the account must not exist either. Submit `/auth/register`
with a new username `rollback_test`, valid e-mail/password and a 51-character display name (which exceeds
`VARCHAR(50)` on `user_profiles.display_name`). Expected: 400 response with "Display name must be at most 50
characters." under Display name, and the `users` insert is rolled back:
```sql
SELECT COUNT(*) AS accounts_left FROM users WHERE username = 'rollback_test';   -- 0
```

### FR-02 Log in and log out

**Start:** logged out. Accounts: `demo` / `demo123`, and one suspended account:

```sql
SELECT username FROM users WHERE NOT is_active ORDER BY user_id LIMIT 1;   -- password: password123
```

**Steps and expected results**

1. Click **Log in** in the navigation bar (`/auth/login`), enter `demo` in **Username or e-mail** and
   `demo123` in **Password**, click **Log in**.
   Expected: flash message "Logged in.", the navigation bar shows "Demo Oyuncu" and **Log out**, and
   **My collection** and **My dashboard** are visible.
2. Check that the login time was recorded:
   ```sql
   SELECT last_login_at > now() - interval '1 minute' AS just_now FROM users WHERE username = 'demo';   -- t
   ```
3. Click **Log out**, then log in again with the e-mail `demo@tabletop.test` instead of the username.
   Expected: the same result.
4. Click **Log out** (`/auth/logout`). Expected: flash message "Logged out.", the navigation bar shows
   **Register** and **Log in**, and opening `/collection/` redirects to `/auth/login`.
5. Open `/dev/login-as`. Expected: `404 Not Found` (the temporary development login blueprint is removed).

**Rules to try**

| Input | Expected |
|---|---|
| `demo` with a wrong password | Stays on `/auth/login` (400) with "Wrong username or password."; `last_login_at` does not change |
| A username that does not exist | The same message ("Wrong username or password."), so the form does not reveal which accounts exist |
| The suspended account with the right password | Refused (400) with "This account is suspended." |
| `/collection/`, `/plays/`, `/auth/profile` or `/games/new` while logged out | Redirect to `/auth/login` (NFR-01) |

### FR-03 Profile, password, delete own account

**Start:** logged in as the account created in FR-01 (`test_oyuncu`). For the deletion check, the account
needs an upcoming event that it hosts and a past one; if FR-10 is not built yet, log in as this host instead:

```sql
SELECT u.username FROM users u
WHERE u.is_active
  AND EXISTS (SELECT 1 FROM events e WHERE e.host_id = u.user_id AND e.start_time > now() AND e.status = 'scheduled')
  AND EXISTS (SELECT 1 FROM events e WHERE e.host_id = u.user_id AND e.start_time < now())
ORDER BY u.user_id LIMIT 1;   -- password: password123
```

Note one upcoming event id hosted by that user before step 4:

```sql
SELECT e.event_id, e.host_id, e.status FROM events e
JOIN users u ON u.user_id = e.host_id
WHERE u.username = '<username>' AND e.start_time > now()
ORDER BY e.event_id LIMIT 1;
```

**Steps and expected results**

1. Click your name chip in the navigation bar to open `/auth/profile`. Expected: username, e-mail, role,
   display name, city, district, experience level and bio are shown.
2. Change **District** to "Beşiktaş", **Experience level** to "Intermediate" and write a bio, then click
   **Save profile**. Expected: flash message "Profile updated." and the new values on the page.
   ```sql
   SELECT p.district, p.experience_level, p.updated_at > now() - interval '1 minute' AS just_now
   FROM user_profiles p JOIN users u ON u.user_id = p.user_id WHERE u.username = '<username>';
   ```
3. Under **Change password**, enter the current password, a new password twice, and click **Change password**.
   Expected: flash message "Password changed.". Log out and try the old password (refused) and the new
   password (succeeds).
4. Note the user's `user_id` and upcoming `event_id`. Under **Delete account**, tick
   "I understand my account will be permanently deleted.", click **Delete account**, and confirm.
   Expected: flash message "Your account has been deleted.", logged out, and logging in with the old
   credentials is refused.
5. Check what was removed (`CASCADE`) and what was kept (`SET NULL` + upcoming event cancelled):
   ```sql
   SELECT (SELECT COUNT(*) FROM users               WHERE user_id   = <id>) AS account,        -- 0
          (SELECT COUNT(*) FROM user_profiles       WHERE user_id   = <id>) AS profile,        -- 0
          (SELECT COUNT(*) FROM collection_items    WHERE user_id   = <id>) AS collection,     -- 0
          (SELECT COUNT(*) FROM event_registrations WHERE user_id   = <id>) AS registrations,  -- 0
          (SELECT COUNT(*) FROM game_reviews        WHERE user_id   = <id>) AS reviews;        -- 0
   ```
   ```sql
   SELECT event_id, host_id, status FROM events WHERE event_id = <event_id>;
   -- host_id is NULL, status = 'cancelled'
   ```

**Rules to try**

| Input | Expected |
|---|---|
| A wrong current password when changing the password | Refused (400) with "Current password is wrong." under Current password; password does not change |
| Deleting without ticking the confirmation box | Refused (400) with "Tick the confirmation box before deleting your account."; account stays |
| An experience level outside the list (edited request) | Refused (400) by `CHECK (experience_level IN (...))` with "Choose beginner, intermediate or experienced." |
| `/auth/profile` while logged out | Redirect to `/auth/login` |

### FR-04 Admin user management

**Start:** logged in as `admin` / `admin123`. A normal active user to work on:

```sql
SELECT user_id, username FROM users WHERE role = 'user' AND is_active ORDER BY user_id DESC LIMIT 1;
```

**Steps and expected results**

1. Click **Admin** in the navigation bar (`/admin/users`). Expected: a searchable, paginated list (15 per
   page) with events hosted, events attended, no-shows and no-show rate per user (Q-01). Users without
   activity appear with `0`, and the rate shows `–` for users with no marked attendance.
2. Compare the first rows with Q-01 in `db/sql/harun_accounts.sql`: the numbers are the same.
3. Find the chosen user using the search box and click **Suspend**. Expected: flash message
   "User `<username>` suspended." and the status badge changes to **Suspended**.
   ```sql
   SELECT is_active FROM users WHERE username = '<username>';   -- f
   ```
4. Log out and try to log in as that user (password `password123`). Expected: refused with
   "This account is suspended." (FR-02).
5. Log back in as `admin`, open `/admin/users`, click **Reactivate** and then **Make admin** on that user.
   Expected: status badge **Active** and role badge **admin**.
   ```sql
   SELECT is_active, role FROM users WHERE username = '<username>';   -- t, admin
   ```
6. Click **Monthly report** (`/admin/report`). Expected: one row per month with new users, events created,
   plays recorded and average confirmed participants per event (Q-02), matching Q-02 in
   `db/sql/harun_accounts.sql`.

**Rules to try**

| Input | Expected |
|---|---|
| `/admin/users` or `/admin/report` as `demo` | `403 Forbidden` |
| `/admin/users` or `/admin/report` while logged out | Redirect to `/auth/login` |
| Admin tries to suspend himself (`POST /admin/users/<admin_id>/toggle-active`) | Refused with "You cannot suspend your own account."; account stays active (UI hides the buttons on own row) |
| Admin tries to demote himself (`POST /admin/users/<admin_id>/role` with `role=user`) | Refused with "You cannot remove your own admin role."; role stays `admin` |
| A role outside `user` / `admin` (edited request) | Refused (400) by `CHECK (role IN ('user', 'admin'))` with "Invalid role. Choose 'user' or 'admin'." |

## Catalog and collections (Osman Nurullah Okutan)

### FR-05 Browse and search the catalog

**Start:** nobody needs to be logged in.

**Steps and expected results**

1. Click **Games** in the navigation bar (`/games/`). Expected: a table of games with year, players,
   minutes, age, owners and rating, and the line "519 games found. Page 1 of 26." Most-owned games are
   first; the owner count counts active users only.
2. Click **Next**. Expected: page 2 of 26 with 20 other games; **Previous** goes back.
3. Enter 4 in **Players** and 60 in **Max minutes**, click **Search**.
   Expected: Carcassonne is in the list, Twilight Imperium is not, and every row has a player range that
   contains 4 and a play time of at most 60 minutes. The count in the line above the table is smaller.
4. Add the name "ticket". Expected: only games whose name contains "ticket", in any letter case. A part
   from the middle of a name ("icket") finds them too (`ILIKE '%icket%'`, trigram index).
5. Choose a category and search again. Expected: only games of that category; click a game and its
   category badge is on the detail page.
6. Compare one search with Q-03 in `db/sql/osman_catalog.sql` using the same filters: same games, same
   owner counts and ratings.

**Rules to try**

| Input | Expected |
|---|---|
| Filters that match nothing (name "zzzz") | "0 games found" and an empty table, no error |
| `/games/?players=abc&page=xyz` | The values are ignored and the full first page is shown |
| `/games/?page=999` | An empty page, no error |
| A name with a quote, for example `O'Brien` or `'; DROP TABLE games; --` | No error and no effect: the value is a parameter, not part of the SQL |

### FR-06 Admin game and category management

**Start:** logged in as `admin` / `admin123`.

**Steps and expected results**

1. Open `/games/`. Expected: the button **Add game** (it is not there for `demo`).
2. Click **Add game**, enter the name "Test Oyunu", year 2026, players 2 to 4, minutes 30 to 60, minimum
   age 8, tick two categories, save.
   Expected: "Game added to the catalog." and the detail page with both category badges.
   ```sql
   SELECT g.game_id, g.name, COUNT(gc.category_id) AS categories
   FROM games g LEFT JOIN game_categories gc ON gc.game_id = g.game_id
   WHERE g.name = 'Test Oyunu' GROUP BY g.game_id;   -- one row, categories = 2
   ```
3. Click **Edit**, change the maximum players to 5 and tick a different single category, save.
   Expected: "Game updated.", players 2–5, and exactly the one new category (the old links are replaced).
4. Click **Delete** and confirm. Expected: "Game deleted." and the game is gone from the catalog; the
   query of step 2 returns no row.
5. Open the detail page of Catan and click **Delete**.
   Expected: "This game is in a collection or has recorded plays, so it cannot be deleted." and Catan is
   still there (`ON DELETE RESTRICT`).

**Rules to try**

| Input | Expected |
|---|---|
| Maximum players smaller than minimum players | "Max players cannot be less than min players." under the field, red border (`games_players_range`); the form keeps what was typed |
| Maximum minutes smaller than minimum minutes | "Max minutes cannot be less than min minutes." under the field (`games_playtime_range`) |
| Empty name, a letter in a number field, year 1500, age 30 | One message under each wrong field; nothing is saved |
| A second game with the same name and year | "A game with this name and year is already in the catalog." under the name (`games_name_year_uq`) |
| A second game with the same name and no year | The same message: the constraint is `UNIQUE NULLS NOT DISTINCT` |
| `/games/new` as `demo` | `403 Forbidden` |
| `/games/new` while logged out | Redirect to the login page |

**Categories** (same start, `admin`):

1. On `/games/` click **Categories** (`/games/categories`). Expected: the 20 categories with the number of
   games in each.
2. Add the category "Test Kategori". Expected: "Category Test Kategori added." and the row with 0 games.
3. Add "Strategy" again. Expected: "A category with this name already exists." under the name field
   (`UNIQUE (name)`); nothing is added.
4. Give "Test Kategori" to one game (edit the game, tick it), then click **Rename** on the category and
   save it as "Test Kategori 2". Expected: "Category saved." and the new name on the game's page.
5. Click **Delete** on it and confirm. Expected: "Category deleted. Its games stay in the catalog." The
   game is still in the catalog, without the category:
   ```sql
   SELECT COUNT(*) FROM categories WHERE name LIKE 'Test Kategori%';   -- 0
   ```
6. Open `/games/categories` as `demo`. Expected: `403 Forbidden`.

### FR-07 Manage the personal collection

**Start:** logged in as `demo` / `demo123`.

**Steps and expected results**

1. Click **My collection** (`/collection/`). Expected: the heading shows the number of games, and the list
   of games to add contains only games that are not in the collection yet.
2. Choose a game, the condition "new" and the note "Test notu", click **Add**.
   Expected: "Game added to your collection." and the game is in the table with its condition and note.
3. Click **Edit** on that row, change the condition to "worn" and clear the note, save.
   Expected: "Your copy was updated." and the new values in the table.
4. Click **Remove** and confirm. Expected: "Removed from your collection." and the game can be chosen in
   the add list again.
   ```sql
   SELECT COUNT(*) FROM collection_items ci JOIN users u ON u.user_id = ci.user_id
   WHERE u.username = 'demo';   -- the same number as before step 2
   ```

**Rules to try**

| Input | Expected |
|---|---|
| `/collection/` while logged out | Redirect to the login page |
| The edit page of another user's item (`/collection/<item_id>/edit` with a foreign id) | `404 Not Found`: ownership is part of the WHERE clause |
| Deleting another member's copy (edited request) | "This copy is not in your collection." and the copy still exists |
| Adding a game that is already in the collection (edited request, the form does not offer it) | "This game is already in your collection." under the game field (`UNIQUE (user_id, game_id)`) |
| A condition other than new, good or worn (edited request) | "Choose new, good or worn." under the field; nothing changes |
| A note longer than 255 characters (edited request) | "Note can have at most 255 characters." under the field |

### FR-08 Owners of a game

**Start:** logged in as `demo` / `demo123` (guests do not see owners, see the last rule). Use Catan,
which many users own.

**Steps and expected results**

1. Open `/games/`, click **Catan**. Expected: under **Owners (n)** a table with the owner's name,
   district and the condition of his copy, ordered by district.
2. Compare *n* with the database (suspended users are not listed):
   ```sql
   SELECT COUNT(*) FROM collection_items ci
   JOIN games g ON g.game_id = ci.game_id
   JOIN users u ON u.user_id = ci.user_id
   WHERE g.name = 'Catan' AND u.is_active;
   ```
3. Click an owner. Expected: his collection (`/collection/user/<id>`) with Catan in it.
4. Open the detail page of a game nobody owns
   (`SELECT g.game_id FROM games g WHERE NOT EXISTS (SELECT 1 FROM collection_items ci WHERE ci.game_id = g.game_id) LIMIT 1;`).
   Expected: "Nobody owns this game yet."

**Rules to try**

| Input | Expected |
|---|---|
| `/collection/user/<id>` of a suspended user | `404 Not Found` |
| `/games/999999` | `404 Not Found` |
| Logged out: the detail page of Catan | "Owners (n)" with the number, and "Log in to see who owns this game and where." instead of the table |
| Logged out: `/collection/user/<id>` | Redirect to the login page (M1 user roles: guests cannot see collections) |

## Venues and events (Muhammet Böler)

### FR-09 Venues

**Start:** logged in as `demo` / `demo123`.

**Steps and expected results**

1. Click **Venues** in the navigation bar (`/venues/`). Expected: the list of venues with type, district, address, capacity and event count.
2. Click **Add venue** (`/venues/new`), enter name "Test Oyun Kafe", type "Board game café" (`cafe`), city "İstanbul", district "Kadıköy", address "Moda Cad. No: 12", capacity 12, and click **Save venue**.
   Expected: flash message "Venue added.", redirected to `/venues/`, and "Test Oyun Kafe" appears in the list.
   ```sql
   SELECT v.venue_id, v.capacity, u.username AS created_by
   FROM venues v JOIN users u ON u.user_id = v.created_by WHERE v.name = 'Test Oyun Kafe';   -- demo
   ```
3. Click **Edit** on "Test Oyun Kafe" (`/venues/<venue_id>/edit`), change capacity to 16, and click **Save changes**.
   Expected: flash message "Venue updated." and the new capacity (16) is shown in the list.
4. Click **Delete** on "Test Oyun Kafe" and confirm.
   Expected: flash message "Venue deleted." and the venue is gone from the list.

**Rules to try**

| Input | Refused by | Message |
|---|---|---|
| Capacity 1 or 101 | Form check and `CHECK (capacity BETWEEN 2 AND 100)` | "Capacity must be at least 2." / "Capacity must be at most 100." under the capacity field |
| A type outside home / cafe / club / other (edited request) | Form check and `CHECK (venue_type IN (...))` | "Choose home, cafe, club or other." under the type field |
| Editing a venue that another user created | Ownership check (`created_by != current_user`) and `WHERE created_by = <current user>` | No **Edit** button on the row; opening `/venues/<id>/edit` directly returns `403 Forbidden` |
| Deleting a venue that an event uses | `ON DELETE RESTRICT` | Flash message "This venue has events, so it cannot be deleted." and the venue stays |
| Lowering the capacity below an existing scheduled event's player limit | Application check against `MAX(max_players)` of scheduled events at that venue | Refused with "Capacity cannot be less than `<n>`, the largest player limit of an event at this venue." under the capacity field |
| `/venues/new` while logged out | `@login_required` | Redirect to `/auth/login` with "Please log in first." |

### FR-10 Create an event

**Start:** logged in as `demo` / `demo123`. A venue and its capacity:

```sql
SELECT venue_id, name, capacity FROM venues WHERE capacity BETWEEN 8 AND 16 ORDER BY venue_id LIMIT 1;
```

**Steps and expected results**

1. Click **Events** (`/events/`) and then **Create event** (`/events/new`). Choose the venue, enter title "Test Strateji Gecesi", a start one week from now, an end four hours later, player limit 6, experience level "Any level" (`any`), and click **Create event**.
   Expected: flash message "Event created. You are registered as the host.", redirected to `/events/<event_id>`, showing host "Demo Oyuncu", `1 / 6 confirmed` and `5 free seats`.
2. Check that the event and the host's registration were written together:
   ```sql
   SELECT e.event_id, e.status, r.status AS host_registration
   FROM events e
   JOIN users u ON u.user_id = e.host_id
   JOIN event_registrations r ON r.event_id = e.event_id AND r.user_id = e.host_id
   WHERE e.title = 'Test Strateji Gecesi' AND u.username = 'demo';   -- scheduled, confirmed
   ```

**Rules to try** (nothing is saved)

| Input | Refused by | Message |
|---|---|---|
| More players than the venue's capacity | trigger `events_capacity_check` | "Player limit exceeds the selected venue's capacity (max_players (…) exceeds the capacity of venue …)." under the player limit field |
| An end before the start | Form check and `CHECK events_time_order` | "End time must be after start time." under the end time field |
| 1 player or 31 players | Form check and `CHECK (max_players BETWEEN 2 AND 30)` | "Player limit must be at least 2." / "Player limit must be at most 30." under the player limit field |
| A start in the past | Form check (`start_time <= now()` in `Europe/Istanbul`) | Refused with "Start time must be in the future." under the start time field |
| `/events/new` while logged out | `@login_required` | Redirect to `/auth/login` with "Please log in first." |

**The transaction:** in `app/events/queries.py` (`create_event`), `INSERT INTO events ... RETURNING event_id` and `INSERT INTO event_registrations (..., 'confirmed')` run on the same psycopg2 connection before a single `db.commit()`; any `psycopg2.Error` calls `db.rollback()`, so the event row is never committed without the host's registration.

### FR-11 Edit, cancel and delete an event

**Start:** logged in as `demo`, host of the event created in FR-10. For the last steps also `admin` / `admin123`.

**Steps and expected results**

1. Open the event (`/events/<event_id>`) and click **Edit** (`/events/<event_id>/edit`). Change the title and the player limit to 8, then click **Save changes**.
   Expected: flash message "Event updated.", the new values appear on the detail page, and `updated_at` changes.
2. Click **Cancel event** (`POST /events/<event_id>/cancel-event`) and confirm. Expected: flash message "Event cancelled.", the **Cancelled** badge appears on the detail page, the event no longer appears in `/events/` (FR-12), and its registrations still exist.
   ```sql
   SELECT e.status, COUNT(r.user_id) AS registrations
   FROM events e LEFT JOIN event_registrations r ON r.event_id = e.event_id
   WHERE e.title LIKE 'Test Strateji Gecesi%' GROUP BY e.event_id;   -- cancelled, >= 1
   ```
3. Log in as `admin`, open the event (`/events/<event_id>`) and click **Delete** (`POST /events/<event_id>/delete`) and confirm.
   Expected: flash message "Event deleted.", redirected to `/events/`, and the event along with its registrations, game offers and plays are removed (`ON DELETE CASCADE`).

**Rules to try**

| Input | Refused by | Expected |
|---|---|---|
| Editing an event as a user who is not the host (or admin) | Ownership check and `WHERE host_id = <current user>` | No **Edit** button on the page; `/events/<id>/edit` returns `403 Forbidden` |
| Editing an event that has already started (as host) | `event.has_started` check and `AND start_time > now()` in the UPDATE | No **Edit** button; opening `/events/<id>/edit` redirects to `/events/<id>` with flash message "Only upcoming scheduled events can be edited." |
| Raising the player limit above the venue's capacity | trigger `events_capacity_check` | Refused with "Player limit exceeds the selected venue's capacity (...)." under the field; the limit does not change |
| Lowering the player limit below the number of confirmed participants | Form/route check against `confirmed_count` | Refused with "Player limit cannot be less than the number of confirmed participants (`<n>`)." under the player limit field |
| Deleting an event as a normal user | `@admin_required` | No **Delete** button; `POST /events/<id>/delete` returns `403 Forbidden` |

### FR-12 Upcoming events with filters

**Start:** guest (no login required).

**Steps and expected results**

1. Click **Events** in the navigation bar (`/events/`). Expected: only scheduled events that start in the future, earliest first (20 per page), each showing date/time in `Europe/Istanbul`, venue, district, experience level, confirmed/max seats and free seats.
2. Compare the free seats of one event with the database:
   ```sql
   SELECT e.event_id, e.title,
          e.max_players - COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed') AS free_seats
   FROM events e LEFT JOIN event_registrations r ON r.event_id = e.event_id
   WHERE e.status = 'scheduled' AND e.start_time > now()
   GROUP BY e.event_id ORDER BY e.start_time LIMIT 5;
   ```
3. Select "Kadıköy" in **District** and click **Filter**. Expected: only events at venues in Kadıköy.
4. Select "Beginner" in **Experience level** and click **Filter**. Expected: events for beginners and events for any level (`any`).
5. Select "Catan" in **Game** and click **Filter**. Expected: only events where a copy of Catan is offered and not rejected.
6. Tick **Only events with free seats** and click **Filter**. Expected: no event with `0 free` appears.
7. Compare one filtered list with Q-04 in `db/sql/muhammet_events.sql` using the same filter values.
8. Click **Venues** → **Popular venues** (`/venues/popular`). Expected: up to 15 venues with scheduled events in the last 90 days, showing events held and average fill rate %, matching Q-05.

**Rules to try**

| Input | Expected |
|---|---|
| Filters that match nothing | "No upcoming game nights match these filters.", no error |
| A cancelled event (FR-11) or a past event | Not in the `/events/` list |
| A full event without the "Only events with free seats" filter | Listed with `0 free` badge |

## Registrations and event games (Ahmet Arif Akçay)

### FR-13 Games for an event

<<<<<<< HEAD
> [!WARNING]
> **Draft, page not built yet.** Written by Efe from `db/sql/ahmet_registrations.sql` and the Milestone 1 and 2 reports, so the SQL checks are real but every URL, button label and message marked ⟦?⟧ is an assumption.
> `TODO(ahmet)`: when the page exists (issue #30), replace the ⟦?⟧ items with the real ones, correct the steps, and set the row in the status table to "written". Ahmet Arif Akçay owns this scenario.

**Start:** an upcoming event, its host, and a confirmed participant who owns a game that is not offered
for the event yet:

```sql
=======
**Start:** an upcoming event, its host, and a confirmed participant who owns a game that is not offered for the event yet:

```
>>>>>>> part/registrations-ahmet
SELECT e.event_id, hu.username AS host, pu.username AS participant, g.name AS game
FROM events e
JOIN users hu ON hu.user_id = e.host_id
JOIN event_registrations r ON r.event_id = e.event_id AND r.status = 'confirmed' AND r.user_id <> e.host_id
JOIN users pu ON pu.user_id = r.user_id AND pu.is_active
JOIN collection_items ci ON ci.user_id = r.user_id
JOIN games g ON g.game_id = ci.game_id
WHERE e.status = 'scheduled' AND e.start_time > now() AND hu.is_active
  AND NOT EXISTS (SELECT 1 FROM event_games eg WHERE eg.event_id = e.event_id AND eg.item_id = ci.item_id)
ORDER BY e.start_time LIMIT 1;   -- passwords: password123
```

**Steps and expected results**

<<<<<<< HEAD
1. Log in as the participant, open the event `/events/<event_id>` ⟦?⟧ and offer ⟦?⟧ the game.
   Expected: the game is in the event's game list as "pending", with the participant as its owner.
2. Log in as the host and approve ⟦?⟧ it. Expected: the status is "approved".
   ```sql
=======
1. Log in as the participant (`/dev/login-as`) and open `/events/<event_id>/participants`. Under **Games for this night**, choose `<game>` in the list below the table and click **Offer this game**. Expected: "Game offered. The host has to approve it." and the game is in the table with the participant as "Brought by" and the badge **Waiting for the host**.
2. Log in as the host, open the same page and click **Approve** on that row. Expected: "Game approved." and the badge **Approved**.

   ```
>>>>>>> part/registrations-ahmet
   SELECT g.name, eg.status FROM event_games eg
   JOIN collection_items ci ON ci.item_id = eg.item_id JOIN games g ON g.game_id = ci.game_id
   WHERE eg.event_id = <event_id>;
   ```
<<<<<<< HEAD
3. The game now appears in the "Brought to this game night" group when a play is recorded (FR-17), and the
   event is found by the game filter of FR-12.
4. As the host, remove ⟦?⟧ the game from the event. Expected: it is gone from the list.

**Rules to try**

| Input | Refused by | Expected |
|---|---|---|
| Offering the same copy twice | `PRIMARY KEY (event_id, item_id)` | Refused ⟦?⟧ |
| Offering a copy that belongs to someone else (edited request) | Ownership check in the insert | Refused, nothing is inserted |
| Offering as a user who is waitlisted or not registered | Participant check in the insert | No offer form ⟦?⟧; an edited request is refused |
| Approving as a participant who is not the host | Host check | 403 ⟦?⟧ |
| Removing the copy from the owner's collection (FR-07) | `ON DELETE CASCADE` | The offer disappears from the event |

`TODO(ahmet)`: decide whether the host's own copies are approved at once or also start as "pending", and
document it here.

### FR-14 Register for an event with waitlist

> [!WARNING]
> **Draft, page not built yet.** Written by Efe from `db/sql/ahmet_registrations.sql` and the Milestone 1 and 2 reports, so the SQL checks are real but every URL, button label and message marked ⟦?⟧ is an assumption.
> `TODO(ahmet)`: when the page exists (issue #27), replace the ⟦?⟧ items with the real ones, correct the steps, and set the row in the status table to "written". Ahmet Arif Akçay owns this scenario.

**Start:** an upcoming event with exactly one free seat, and two active users who are not registered for it:

```sql
=======

3. An approved game is in the group "Brought to this game night" of the play form (FR-17) once the game night has started, and the event is found by the game filter of FR-12.
4. As the host, click **Remove** on the row and confirm. Expected: "Game removed from the list." and the row is gone. (**Reject** sets the badge **Rejected** and the message "Game rejected.")
5. The host's own copies need no approval. As the host, offer one of your own games. Expected: "Game added to the list." and the badge **Approved** at once.

**Rules to try**

| Input                                                         | Refused by                        | Expected                                                                                                                                  |
| ------------------------------------------------------------- | --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Offering the same copy twice                                  | `PRIMARY KEY (event_id, item_id)` | The copy is no longer in the list; an edited request shows "This copy is already offered for the game night."                              |
| Offering a copy that belongs to someone else (edited request) | Ownership check in the insert     | "You can offer only your own copies, as the host or a confirmed participant, before the game night starts." and nothing is inserted       |
| Offering as a user who is waitlisted or not registered        | Participant check in the insert   | No list and no **Offer this game** button; an edited request shows the same message as above                                              |
| Approving or rejecting as a participant who is not the host   | Host check in the update          | No **Approve** or **Reject** button; an edited request shows "Only the host can approve or reject games, before the game night starts."  |
| Any change after the game night has started                   | `start_time > now()` in the SQL   | No buttons; an edited request shows the same message                                                                                      |
| Removing the copy from the owner's collection (FR-07)         | `ON DELETE CASCADE`               | The offer disappears from the event                                                                                                       |

The host's own copies are approved at once; an attendee's copy starts as "pending".

### FR-14 Register for an event with waitlist

**Start:** an upcoming event with exactly one free seat, and two active users who are not registered for it:

```
>>>>>>> part/registrations-ahmet
SELECT e.event_id, e.max_players,
       COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed') AS confirmed
FROM events e LEFT JOIN event_registrations r ON r.event_id = e.event_id
WHERE e.status = 'scheduled' AND e.start_time > now()
GROUP BY e.event_id
HAVING e.max_players - COUNT(r.user_id) FILTER (WHERE r.status = 'confirmed') = 1
ORDER BY e.start_time LIMIT 1;

SELECT username FROM users u
WHERE is_active AND role = 'user'
  AND NOT EXISTS (SELECT 1 FROM event_registrations r WHERE r.event_id = <event_id> AND r.user_id = u.user_id)
ORDER BY user_id LIMIT 2;   -- passwords: password123
```

**Steps and expected results**

<<<<<<< HEAD
1. Log in as the first user, open the event `/events/<event_id>` ⟦?⟧ and click **Register** ⟦?⟧.
   Expected: "You are registered." ⟦?⟧ and the event shows 0 free seats.
2. Log in as the second user and register for the same event.
   Expected: "The event is full. You are number 1 on the waitlist." ⟦?⟧
3. Check that the limit holds:
   ```sql
=======
1. Log in as the first user (`/dev/login-as`), open `/events/<event_id>/participants` and click **Register**. Expected: "You are registered." The page shows the badge **Confirmed** and "You have a seat.", and the heading shows 0 free seats.
2. Log in as the second user and open the same page. The button now reads **Join the waitlist**. Click it. Expected: "The event is full. You are number 1 on the waitlist." and the badge **On the waitlist** with "You are number 1 in the queue."
3. Check that the limit holds:

   ```
>>>>>>> part/registrations-ahmet
   SELECT e.max_players,
          COUNT(*) FILTER (WHERE r.status = 'confirmed')  AS confirmed,
          COUNT(*) FILTER (WHERE r.status = 'waitlisted') AS waitlisted
   FROM events e JOIN event_registrations r ON r.event_id = e.event_id
   WHERE e.event_id = <event_id> GROUP BY e.event_id;   -- confirmed = max_players
   ```
<<<<<<< HEAD
4. The waitlist of the event shows the second user at position 1 (Q-06).

**Two users at the same moment (NFR-07).** Open two `psql` sessions and register two different users for
an event with one free seat. Run the first three lines in session A, then the same in session B: B waits
at the `FOR UPDATE` until A commits, and then becomes waitlisted.

```sql
=======

4. The **Waitlist** table of the page shows the second user at position 1 (Q-06).

**Two users at the same moment (NFR-07).** Open two `psql` sessions and register two different users for an event with one free seat. Run the first three lines in session A, then the same in session B: B waits at the `FOR UPDATE` until A commits, and then becomes waitlisted.

```
>>>>>>> part/registrations-ahmet
BEGIN;
SELECT event_id FROM events WHERE event_id = <event_id> FOR UPDATE;
-- the INSERT ... SELECT ... CASE of FR-14 from db/sql/ahmet_registrations.sql, with this user's id
COMMIT;
```

Expected: one confirmed and one waitlisted, never two confirmed.

**Rules to try**

<<<<<<< HEAD
| Input | Refused by | Expected |
|---|---|---|
| Registering twice | `PRIMARY KEY (event_id, user_id)` | "You are already registered." ⟦?⟧, still one row |
| Registering for a cancelled or past event | `WHERE` clause of the insert | No **Register** button ⟦?⟧; an edited request inserts nothing |
| Registering again after cancelling (FR-15) | `ON CONFLICT ... DO UPDATE` | Allowed: the same row becomes confirmed or waitlisted, with a new `registered_at` |
| Registering while logged out | Login needed | Redirect to the login page |

### FR-15 Cancel a registration, promote the waitlist

> [!WARNING]
> **Draft, page not built yet.** Written by Efe from `db/sql/ahmet_registrations.sql` and the Milestone 1 and 2 reports, so the SQL checks are real but every URL, button label and message marked ⟦?⟧ is an assumption.
> `TODO(ahmet)`: when the page exists (issue #28), replace the ⟦?⟧ items with the real ones, correct the steps, and set the row in the status table to "written". Ahmet Arif Akçay owns this scenario.

**Start:** the event of FR-14, which is full and has the second user on the waitlist. Logged in as the
first user (confirmed).

**Steps and expected results**

1. Open the event and click **Cancel registration** ⟦?⟧, confirm.
   Expected: "Your registration is cancelled." ⟦?⟧
2. Check that the seat was given away in the same step:
   ```sql
=======
| Input                                      | Refused by                        | Expected                                                                                                                                             |
| ------------------------------------------ | --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Registering twice                          | `PRIMARY KEY (event_id, user_id)` | No **Register** button; an edited request shows "You are already registered for this game night." and there is still one row                         |
| Registering for a cancelled event          | `WHERE` clause of the insert      | The page says "This game night is cancelled." and has no button; an edited request shows "This game night is cancelled or has already started."     |
| Registering for a game night that started  | `WHERE` clause of the insert      | The page says "This game night has started, so registration is closed."; an edited request shows the same message as above                           |
| Registering again after cancelling (FR-15) | `ON CONFLICT ... DO UPDATE`       | Allowed: the same row becomes confirmed or waitlisted, with a new `registered_at`                                                                    |
| Registering while logged out               | Login needed                      | The page shows **Log in to register**; a request without login goes to the login page with "Please log in first."                                    |

### FR-15 Cancel a registration, promote the waitlist

**Start:** the event of FR-14, which is full and has the second user on the waitlist. Logged in as the first user (confirmed).

**Steps and expected results**

1. Open `/events/<event_id>/participants` and click **Cancel registration**, confirm. Expected: "Your registration is cancelled."
2. Check that the seat was given away in the same step:

   ```
>>>>>>> part/registrations-ahmet
   SELECT u.username, r.status
   FROM event_registrations r JOIN users u ON u.user_id = r.user_id
   WHERE r.event_id = <event_id> AND u.username IN ('<first user>', '<second user>');
   -- first user: cancelled, second user: confirmed
   ```
<<<<<<< HEAD
   The number of confirmed registrations is the same as before, and the cancelled row still exists.
3. Log in as the second user. Expected: the event shows him as confirmed, and his dashboard lists the
   event under upcoming events with the status "confirmed".
=======

   The number of confirmed registrations is the same as before, and the cancelled row still exists.

3. Log in as the second user. Expected: the event page shows the badge **Confirmed**, and his dashboard (`/plays/`) lists the event under upcoming game nights with the registration "Confirmed".
>>>>>>> part/registrations-ahmet
4. With a longer waitlist: after the cancellation, the user who was at position 2 is at position 1 (Q-06).

**Rules to try**

<<<<<<< HEAD
| Input | Expected |
|---|---|
| A waitlisted user cancels | His row becomes cancelled, nobody is promoted, the others move up one position |
| A confirmed user cancels and nobody is waitlisted | One more free seat, nobody is promoted |
| The host cancels his own registration | `TODO(ahmet)`: decide whether this is allowed or refused, and document the message ⟦?⟧ |
| Cancelling after the event has started | `TODO(ahmet)`: decide and document ⟦?⟧ |
| Cancelling someone else's registration (edited request) | Refused, nothing changes |

### FR-16 Participant list, removal, attendance

> [!WARNING]
> **Draft, page not built yet.** Written by Efe from `db/sql/ahmet_registrations.sql` and the Milestone 1 and 2 reports, so the SQL checks are real but every URL, button label and message marked ⟦?⟧ is an assumption.
> `TODO(ahmet)`: when the page exists (issue #29), replace the ⟦?⟧ items with the real ones, correct the steps, and set the row in the status table to "written". Ahmet Arif Akçay owns this scenario.

**Start:** logged in as the host of an upcoming event with a waitlist, and later of a past event without
marked attendance. `TODO(ahmet)`: add the two queries that find these events and their hosts.

**Steps and expected results**

1. Open the participant list of the upcoming event `/events/<event_id>/participants` ⟦?⟧.
   Expected: the confirmed participants with their past attendance and no-shows at other events and their
   no-show rate (Q-07), and below them the waitlist with positions (Q-06). A participant without history
   has an empty rate, not 0 %.
2. Compare one participant with Q-07 in `db/sql/ahmet_registrations.sql`: the numbers are the same.
3. Remove ⟦?⟧ a confirmed participant. Expected: his registration is deleted, and the first user on the
   waitlist is confirmed in the same step.
   ```sql
=======
| Input                                                   | Expected                                                                                                                                  |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| A waitlisted user cancels                               | His row becomes cancelled, nobody is promoted, the others move up one position                                                           |
| A confirmed user cancels and nobody is waitlisted       | One more free seat, nobody is promoted                                                                                                    |
| The host cancels his own registration                   | Refused: there is no **Cancel registration** button for the host; an edited request shows "The host cannot cancel the registration. Cancel the game night instead." |
| Cancelling after the event has started                  | Refused: no button; an edited request shows "The game night has already started, so the registration cannot be cancelled."                |
| Cancelling someone else's registration                  | Not possible: the cancel URL always acts on the logged-in member                                                                          |
| Cancelling without an active registration (edited request) | "You have no active registration for this game night."                                                                                 |

### FR-16 Participant list, removal, attendance

**Start:** logged in as the host of an upcoming event with a waitlist, and later of a past event without marked attendance. Find them:

```
-- an upcoming event with a waitlist, and its host
SELECT e.event_id, hu.username AS host
FROM events e JOIN users hu ON hu.user_id = e.host_id AND hu.is_active
WHERE e.status = 'scheduled' AND e.start_time > now()
  AND EXISTS (SELECT 1 FROM event_registrations r
              WHERE r.event_id = e.event_id AND r.status = 'waitlisted')
ORDER BY e.start_time LIMIT 1;   -- password: password123

-- a past event whose attendance is not marked yet, and its host
SELECT e.event_id, hu.username AS host
FROM events e JOIN users hu ON hu.user_id = e.host_id AND hu.is_active
WHERE e.status = 'scheduled' AND e.start_time < now()
  AND EXISTS (SELECT 1 FROM event_registrations r
              WHERE r.event_id = e.event_id AND r.status = 'confirmed' AND r.attendance IS NULL)
ORDER BY e.start_time DESC LIMIT 1;   -- password: password123
```

**Steps and expected results**

1. Log in as the host and open `/events/<event_id>/participants` of the upcoming event. Expected: the **Participants** table has the columns "Attended before", "No-shows before" and "No-show rate" (Q-07), and below it the **Waitlist** table with positions (Q-06). A participant without history has "–" as the rate, not 0 %.
2. Compare one participant with Q-07 in `db/sql/ahmet_registrations.sql`: the numbers are the same.
3. Click **Remove** next to a confirmed participant and confirm. Expected: "Participant removed. The first member on the waitlist now has the seat." His registration is deleted, and the first user on the waitlist is confirmed in the same step.

   ```
>>>>>>> part/registrations-ahmet
   SELECT COUNT(*) FILTER (WHERE r.status = 'confirmed') AS confirmed, e.max_players
   FROM event_registrations r JOIN events e ON e.event_id = r.event_id
   WHERE r.event_id = <event_id> GROUP BY e.max_players;   -- confirmed <= max_players
   ```
<<<<<<< HEAD
4. Open the past event and mark ⟦?⟧ one participant as attended and one as a no-show.
   Expected: both values are saved and shown.
   ```sql
   SELECT u.username, r.attendance FROM event_registrations r JOIN users u ON u.user_id = r.user_id
   WHERE r.event_id = <past event_id> AND r.attendance IS NOT NULL;
   ```
5. A participant marked as a no-show can no longer be chosen as a player when a play is recorded (FR-17).

**Rules to try**

| Input | Refused by | Expected |
|---|---|---|
| Marking attendance for a waitlisted or cancelled registration | `CHECK event_registrations_attendance_confirmed` | Refused; only confirmed rows are offered ⟦?⟧ |
| An attendance value outside attended / no_show (edited request) | `CHECK (attendance IN (...))` | Refused |
| Marking attendance before the event has started | `TODO(ahmet)`: not a database rule. Decide and document | ⟦?⟧ |
| Opening the participant list as a user who is not the host | Host only | 403 ⟦?⟧ |
| The host removes himself | `TODO(ahmet)`: decide and document | ⟦?⟧ |
=======

4. Open the page of the past event as its host. In a row choose **Attended** or **No-show** and click **Save attendance**. Expected: "Attendance saved." and the column **Attendance** shows the value. Do it for one participant of each kind.

   ```
   SELECT u.username, r.attendance FROM event_registrations r JOIN users u ON u.user_id = r.user_id
   WHERE r.event_id = <past event_id> AND r.attendance IS NOT NULL;
   ```

5. Q-07 counts the **other** game nights of a participant, so the rate of the current event does not change. To see the effect, open another game night where the member marked as a no-show is confirmed, as its host: his "No-shows before" went up by one.
6. A participant marked as a no-show can no longer be chosen as a player when a play is recorded (FR-17).

**Rules to try**

| Input                                                           | Refused by                                       | Expected                                                                                                                                               |
| --------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Marking attendance for a waitlisted or cancelled registration   | `CHECK event_registrations_attendance_confirmed` | No selection is offered for them; an edited request shows "The host can mark attendance only for confirmed participants, and only after the game night has started." |
| An attendance value outside attended / no_show (edited request) | Check in the page code and `CHECK (attendance IN (...))` | "Choose attended or no-show."                                                                                                            |
| Marking attendance before the event has started                 | `start_time <= now()` in the SQL                 | No selection is offered, the **Remove** button is shown instead; an edited request shows the same message as above                                    |
| Opening the page as a user who is not the host                  | Host check                                       | The page opens, but without the history columns and without the **Remove** and **Save attendance** buttons; an edited request shows "Only the host can remove participants." |
| The host removes himself                                        | Host check                                       | No **Remove** button on his row; an edited request shows "The host cannot be removed from his own game night."                                         |
| Removing after the game night has started                       | `has_started` check                              | No button; an edited request shows "The game night has already started, so participants cannot be removed."                                            |

>>>>>>> part/registrations-ahmet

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

1. Open `/plays/events/<event_id>`. The page shows the game night, the plays recorded there under
   **Plays**, and the button **Record a play**.
2. Click **Record a play**. The game list starts with the group "Brought to this game night", and the
   player table lists only the participants of this game night.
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
   Expected: "Play updated.", two players on the play page, the chosen player is the winner, 50 minutes.
6. Click **Delete** and confirm. Expected: "Play deleted." and the page of the game night without the play. The query
   of step 4 returns no row, so the result rows were deleted with the session.

**Rules to try** (each one shows a red message and saves nothing)

| Input | Message |
|---|---|
| No player ticked | Choose at least one player. |
| Two players with the same top score and no winner chosen | Choose the winner. |
| A winner who is not ticked as a player | The winner must be one of the players. |
| One player for a game that needs at least two | *game* is for *n* to *m* players, and 1 was chosen. |
| Duration 0 or 2000 | The duration must be between 1 and 1440 minutes. |

**Access to try**

- Log out and open `/plays/events/<event_id>/new`: the login page opens.
- Log in as a user who was not at the event (for example `admin`, if he is not a participant) and open
  the event page: there is no **Record a play** button, and `/plays/events/<event_id>/new` sends him back
  with a warning.
- As the same user, open a play of the event: there are no **Edit** and **Delete** buttons, and
  `/plays/<session_id>/edit` answers 403.
- Open `/plays/events/<id>` of an upcoming event as its host: the page says "This game night has not
  started yet." and has no **Record a play** button.

### FR-18 Personal dashboard

**Start:** logged in as the most active player who can log in (suspended accounts cannot):

```sql
SELECT u.username, COUNT(*) AS plays
FROM play_results pr JOIN users u ON u.user_id = pr.user_id
WHERE u.is_active
GROUP BY u.username ORDER BY plays DESC LIMIT 1;
```

**Steps and expected results**

1. Click **My dashboard** in the navigation bar (`/plays/`).
2. The four numbers at the top show plays, wins, win rate and different games. "plays" equals the
   `plays` value of the query above.
3. **My upcoming game nights** lists the scheduled future events where the user is confirmed or on the
   waitlist, with **Confirmed** or **On the waitlist** under **Registration** and **Host** on his own events.
4. **My past game nights** lists the last 10 events he was confirmed for, with his attendance and, under
   **My plays**, "*n* of *m*" (the plays he took part in, of all plays recorded that night).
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

1. Open `/plays/games`. The list shows the played games with their rank, plays, average players, most
   wins and last played, most played first, 20 per page, with **Next** and **Previous**.
2. Compare the first rows with Q-08 in `db/sql/efe_plays.sql`: same games, same numbers, same winners.
3. Click the first game. The statistics page shows the same plays, average players and at most three
   places under **Most wins** with their number of wins, the latest plays of the game and its reviews.
4. Click a date under **Latest plays**: the play page with its players and scores opens.
5. Click **Catalog page**. The game's page in the catalog shows the same statistics under
   **Play statistics**, and its link "Plays and reviews of this game" leads back.
6. Open the statistics page of a game that was never played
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
2. Choose "4 out of 5", write "Test review" and click **Save my review**. Expected: "Review saved.", the review
   is in the list with the user's name, and the average in the heading has changed.
3. Change the rating to 2 and click **Update my review**. Expected: "Review saved." and still one review
   of this user in the list, now with "2 out of 5".
   ```sql
   SELECT COUNT(*) FROM game_reviews gr JOIN users u ON u.user_id = gr.user_id
   WHERE u.username = '<username>' AND gr.game_id = <game_id>;   -- 1
   ```
4. Click **Delete my review** and confirm. Expected: "Review deleted." and the review is gone.
5. Save a review again, log out and log in as `admin`. Open the same page: every review has the button
   **Remove**. Remove the test review. Expected: "Review removed."

**Rules to try**

- Log in as a user who never played the game and open its statistics page: there is no form, only the
  text "You can review this game after you have played it at a game night."
- Log out and open the page: the text asks to log in, and the reviews are still readable.
- As a normal user, the reviews of other users have no **Remove** button.
