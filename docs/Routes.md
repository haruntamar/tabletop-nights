# 🧭 Routes

Every URL the application answers today, and the areas that arrive with Milestone 3.

Access levels: 🌐 anyone · 🔑 logged-in user · 🛡️ admin.

## Home: `main`

| Method | URL | Access | What it does |
|---|---|---|---|
| GET | `/` | 🌐 | Home page: database status with the row count of every table, and the next five game nights with free seats |

## Game catalog: `catalog` (Osman Nurullah Okutan)

| Method | URL | Access | What it does | Requirement |
|---|---|---|---|---|
| GET | `/games/` | 🌐 | Catalog with search and filters (`q`, `players`, `max_time`, `age`, `category`, `page`), 20 games per page | FR-05 · Q-03 |
| GET | `/games/<game_id>` | 🌐 | Game detail with categories and owners | FR-08 |
| GET, POST | `/games/new` | 🛡️ | Add a game and its categories in one transaction | FR-06 |
| GET, POST | `/games/<game_id>/edit` | 🛡️ | Edit a game and replace its categories | FR-06 |
| POST | `/games/<game_id>/delete` | 🛡️ | Delete a game. Refused while the game is owned or has recorded plays | FR-06 |

## Collections: `collection` (Osman Nurullah Okutan)

| Method | URL | Access | What it does | Requirement |
|---|---|---|---|---|
| GET | `/collection/` | 🔑 | My collection | FR-07 |
| GET | `/collection/user/<user_id>` | 🌐 | Another user's collection | FR-08 |
| POST | `/collection/add` | 🔑 | Add a game to my collection. A game can be listed once | FR-07 |
| GET, POST | `/collection/<item_id>/edit` | 🔑 | Change condition and note of my own copy | FR-07 |
| POST | `/collection/<item_id>/delete` | 🔑 | Remove my own copy | FR-07 |

## Development login: `dev` (temporary)

| Method | URL | Access | What it does |
|---|---|---|---|
| GET, POST | `/dev/login-as` | 🌐 | Pick a user from a list and log in as that user. No password |
| GET | `/dev/logout` | 🌐 | Log out |

> [!WARNING]
> The `dev` blueprint exists only so that the other areas can be developed before the real login is ready.
> It is removed when the `auth` blueprint is merged.

## Coming with Milestone 3

| Blueprint | Pages | Requirements | Owner |
|---|---|---|---|
| `auth` | Register, log in, log out, profile view and edit, change password, delete account | FR-01 – FR-03 | Harun Yahya Tamar |
| `admin` | User list, suspend and role change, monthly report | FR-04 · Q-01, Q-02 | Harun Yahya Tamar |
| `catalog` (additions) | Category management | FR-06 | Osman Nurullah Okutan |
| `events` | Venue list, create, edit and delete; create, edit and cancel an event; upcoming events with filters; venue popularity | FR-09 – FR-12 · Q-04, Q-05 | Muhammet Böler |
| `registrations` | Register and cancel with waitlist promotion; waitlist positions; participant list with reliability; attendance; offering and approving games | FR-13 – FR-16 · Q-06, Q-07 | Ahmet Arif Akçay |
| `plays` | Record, edit and delete a play; game statistics; personal dashboard; reviews | FR-17 – FR-20 · Q-08, Q-09 | Efe Bekteş |

This page is updated in the same pull request that adds a route.
