# Glossary

One thing has one name, on every page of the application, in the documents and in the code. This page
lists the names, how the interface writes dates and numbers, and the shapes and colours it uses. When
the database uses another word than the screen, the table says so.

## Words

| On the screen | Meaning | In the database | Not on the screen |
|---|---|---|---|
| member | A person with an account | `users`, `user_profiles` | user, account holder |
| admin | A member who manages the catalog and may remove reviews | `users.role = 'admin'` | |
| game | A title in the catalog, with its player count, playing time and minimum age | `games` | |
| catalog | Every game of the site | `games` | database, library |
| category | A kind of game, such as Strategy or Party | `categories`, `game_categories` | genre, tag |
| collection | The games a member owns | `collection_items` | library, shelf |
| copy | One game in a collection, with its condition (new, good or worn) | a row of `collection_items` | collection item, item |
| owner | A member who has a copy of a game | | |
| venue | Where a game night takes place, a café, a club or a home | `venues` | place, location |
| game night | An evening with a host, a venue, a start and an end time and a number of seats | `events` | event |
| host | The member who runs a game night | `events.host_id` | organiser |
| seat | One place at the table of a game night. Free seats are computed, never stored | `events.max_players` | spot, slot |
| registration | A member's request for a seat. It is confirmed, on the waitlist or cancelled | `event_registrations` | booking, sign-up |
| waitlist | The registrations that wait for a free seat, first come, first served | `status = 'waitlisted'` | queue |
| participant | A member whose registration is confirmed and who was not marked as a no-show | `PARTICIPANT_CONDITION` in `app/plays/queries.py` | attendee |
| no-show | A participant who did not come, as marked by the host | `attendance = 'no_show'` | |
| brought game | A copy that a participant brings to a game night, approved by the host | `event_games`, `status = 'approved'` | planned game |
| play | One game played at a game night, with its players, scores and winner | `play_sessions`, `play_results` | session, match, result |
| player | A participant who took part in a play | a row of `play_results` | |
| winner | The player who won a play. Without a choice, the highest score wins | `play_results.is_winner` | |
| win rate | Wins divided by plays, in percent | | |
| review | A rating from 1 to 5 of a game the member has played, with an optional comment | `game_reviews` | |

The requirements and the database say *event* where the screen says *game night*, because the course
documents were written that way. Code and SQL keep the table names.

## Writing

| What | How | Example |
|---|---|---|
| Date and time | Day without a leading zero, month as a word, 24-hour clock | 12 Dec 2026, 18:00 |
| A recent moment | The same without the year | 5 Dec, 17:42 |
| An upcoming game night | Weekday, date and both times | Sat 12 Dec, 18:00–22:00 |
| A day in the calendar | In full | Saturday 12 December 2026 |
| Ranges | En dash, no spaces, and one number when both ends are equal | 2–4 players, 2 players, 60–90 min |
| Counts | The noun agrees with the number | 1 play, 2 plays |
| Large numbers | A comma between thousands | 1,234 |
| Averages | One decimal | 3.5 players |
| Ratings | Out of 5, or a star where space is short | 4 out of 5, ★ 4.3 |
| Places | Istanbul in English, districts in Turkish | Kadıköy, Beşiktaş |

The filters are `dt`, `dt_short`, `schedule`, `day`, `day_short`, `span` (for ranges) and `place` (a venue with its district, which is not repeated when the name already says it) in `app/__init__.py`.

Sentences end with a full stop. The interface uses no semicolons, no middle dots as separators and no
colons in sentences (a colon belongs only to a clock time or to code). Headings name what follows,
such as "Upcoming game nights" or "Most wins", and buttons say what they do, such as "Record a play" or
"Suggest another".

## Shapes

Corners are squircles, curves that run into the straight edge without a visible joint. Browsers that know
`corner-shape` (Chromium) draw them, the others draw ordinary rounded corners. The radii are the
`--r-*` variables at the top of `app/static/css/app.css`, and the images in `docs/assets` draw the same
curve as SVG paths.

Circles remain only for things that are round. The table and its seats, the pips of the die, the
play-count tokens on the board and radio buttons.

## Colours

Each of the five areas has one colour, in the application, in the diagrams and on the home page, where
each of the five numbers under the title is counted in the tables of one area.

| Area (as in AGENTS.md) | Application | Diagrams |
|---|---|---|
| Accounts and admin | `#7c9bff` | `#4263EB` |
| Catalog and collections | `#2dd4a7` | `#0CA678` |
| Venues and events | `#ffb020` | `#F08C00` |
| Registrations and event games | `#c77dff` | `#9C36B5` |
| Plays and reviews | `#ff6b6b` | `#E03131` |

Amber (`#ffb547` to `#ff8a3d`) is the lamp over the table. It marks what can be clicked and the
numbers to look at.
