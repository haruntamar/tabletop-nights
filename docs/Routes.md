# 🧭 Routes

Every URL the application answers today, and the areas that arrive with Milestone 3.

## Site map

Who can reach what. The border of a box is the access level, the colour is the feature area.

```mermaid
flowchart LR
    HOME(["/<br/>home"]):::shared

    subgraph PUB["🌐 Anyone"]
        direction TB
        G["/games/<br/>catalog and search"]:::catalog
        GD["/games/‹id›<br/>game, owner count"]:::catalog
        MP["/plays/games<br/>most played"]:::plays
        GS["/plays/games/‹id›<br/>statistics and reviews"]:::plays
        EP["/plays/events/‹id›<br/>plays of an event"]:::plays
        PD["/plays/‹id›<br/>one play"]:::plays
    end

    subgraph USER["🔑 Logged-in user"]
        direction TB
        MC["/collection/<br/>my collection"]:::catalog
        UC["/collection/user/‹id›<br/>someone's collection,<br/>owners of a game"]:::catalog
        DB["/plays/<br/>my dashboard"]:::plays
        RV["review a game<br/>after playing it"]:::plays
    end

    subgraph PART["🎲 Host or participant of the event"]
        direction TB
        NP["/plays/events/‹id›/new<br/>record a play"]:::plays
        ED["/plays/‹id›/edit · delete<br/>recorder or host only"]:::plays
    end

    subgraph ADMIN["🛡️ Admin"]
        direction TB
        GN["/games/new · edit · delete<br/>manage the catalog"]:::catalog
        GC["/games/categories<br/>manage categories"]:::catalog
        RR["remove any review"]:::plays
    end

    HOME --> G --> GD --> GS
    HOME --> MP --> GS --> PD
    HOME --> DB --> EP --> PD
    GD --> UC
    HOME --> MC
    GS --> RV
    EP --> NP
    PD --> ED
    G --> GN
    GS --> RR

    style PUB fill:none,stroke:#868E96,stroke-dasharray:5 4
    style USER fill:none,stroke:#1971C2,stroke-width:2px
    style PART fill:none,stroke:#9C36B5,stroke-width:2px
    style ADMIN fill:none,stroke:#E03131,stroke-width:2px
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

Access levels in the tables below: 🌐 anyone · 🔑 logged-in user · 🎲 host or participant · 🛡️ admin.

## Home: `main`

| Method | URL | Access | What it does |
|---|---|:---:|---|
| ![GET][get] | `/` | 🌐 | Home page, drawn from live data. The next game nights with one dot per seat, the 19 most played games as a board (Q-08), a calendar of the plays of the last 26 weeks, the latest plays, the members with the most wins, What to play tonight, and the row count of every table. Every section can show the SQL behind it |
| ![GET][get] | `/suggest?players=<1-6>` | 🌐 | JSON for What to play tonight. One random game for that many players that at least one active member owns (`ORDER BY random()`), with its owners, rating and number of plays, as numbers and as the sentences the page shows. 400 for other numbers |

## Game catalog: `catalog`

![Osman](https://img.shields.io/badge/Catalog_and_collections-Osman-0CA678?style=flat-square)

| Method | URL | Access | What it does | Requirement |
|---|---|:---:|---|---|
| ![GET][get] | `/games/` | 🌐 | Catalog with search and filters (`q`, `players`, `max_time`, `age`, `category`, `page`), 20 games per page | FR-05 · Q-03 |
| ![GET][get] | `/games/<game_id>` | 🌐 | Game detail with categories and play statistics. The owners list (name, district, condition) only for logged-in users; guests see the number of owners | FR-08, FR-19 |
| ![GET][get] ![POST][post] | `/games/new` | 🛡️ | Add a game and its categories in one transaction | FR-06 |
| ![GET][get] ![POST][post] | `/games/<game_id>/edit` | 🛡️ | Edit a game and replace its categories | FR-06 |
| ![POST][post] | `/games/<game_id>/delete` | 🛡️ | Delete a game. Refused while the game is owned or has recorded plays | FR-06 |
| ![GET][get] ![POST][post] | `/games/categories` | 🛡️ | List categories with their number of games; add a category (a duplicate name shows a message) | FR-06 |
| ![GET][get] ![POST][post] | `/games/categories/<category_id>/edit` | 🛡️ | Rename a category or change its description | FR-06 |
| ![POST][post] | `/games/categories/<category_id>/delete` | 🛡️ | Delete a category. Only its links to games go; the games stay | FR-06 |

## Collections: `collection`

![Osman](https://img.shields.io/badge/Catalog_and_collections-Osman-0CA678?style=flat-square)

| Method | URL | Access | What it does | Requirement |
|---|---|:---:|---|---|
| ![GET][get] | `/collection/` | 🔑 | My collection | FR-07 |
| ![GET][get] | `/collection/user/<user_id>` | 🔑 | Another user's collection (guests cannot see collections, M1 user roles) | FR-08 |
| ![POST][post] | `/collection/add` | 🔑 | Add a game to my collection. A game can be listed once | FR-07 |
| ![GET][get] ![POST][post] | `/collection/<item_id>/edit` | 🔑 | Change condition and note of my own copy | FR-07 |
| ![POST][post] | `/collection/<item_id>/delete` | 🔑 | Remove my own copy | FR-07 |

## Plays, statistics and reviews: `plays`

![Efe](https://img.shields.io/badge/Plays_and_reviews-Efe-E03131?style=flat-square)

| Method | URL | Access | What it does | Requirement |
|---|---|:---:|---|---|
| ![GET][get] | `/plays/` | 🔑 | Personal dashboard: totals, upcoming and past events, plays / wins / win rate per game, recent plays, own reviews | FR-18 · Q-09 |
| ![GET][get] | `/plays/events/<event_id>` | 🌐 | Games played at an event | FR-17 |
| ![GET][get] ![POST][post] | `/plays/events/<event_id>/new` | 🎲 | Record a play: game, start, duration, notes, players with scores, winner. One transaction | FR-17 |
| ![GET][get] | `/plays/<session_id>` | 🌐 | One play with its players, scores and winner | FR-17 |
| ![GET][get] ![POST][post] | `/plays/<session_id>/edit` | 🎲 | Edit the play and replace its results. Recorder or host only | FR-17 |
| ![POST][post] | `/plays/<session_id>/delete` | 🎲 | Delete the play; its results are deleted with it. Recorder or host only | FR-17 |
| ![GET][get] | `/plays/games` | 🌐 | Most played games, 20 per page | FR-19 · Q-08 |
| ![GET][get] | `/plays/games/<game_id>` | 🌐 | Statistics of one game, its recent plays and its reviews | FR-19 · Q-08 |
| ![POST][post] | `/plays/games/<game_id>/review` | 🔑 | Write or update my review. Saved only if I have played the game | FR-20 |
| ![POST][post] | `/plays/games/<game_id>/review/delete` | 🔑 | Delete my review | FR-20 |
| ![POST][post] | `/plays/games/<game_id>/reviews/<user_id>/delete` | 🛡️ | Remove any review | FR-20 |

> [!NOTE]
> Everything that changes data is a `POST`. A `GET` never writes, so reloading or sharing a link is safe.

## Registrations and event games: `registrations`

![Ahmet](https://img.shields.io/badge/Registrations_and_event_games-Ahmet-9C36B5?style=flat-square)

| Method | URL | Access | What it does | Requirement |
|---|---|:---:|---|---|
| ![GET][get] | `/events/<event_id>/participants` | 🌐 | Seats taken and free, the confirmed participants, the waitlist with positions (Q-06) and the games offered for the game night. The host also sees the past attendance of every participant (Q-07) and the buttons to remove and to mark attendance | FR-13 – FR-16 · Q-06, Q-07 |
| ![POST][post] | `/events/<event_id>/register` | 🔑 | Register. Confirmed while a seat is free, otherwise waitlisted. One transaction with a row lock on the event | FR-14 |
| ![POST][post] | `/events/<event_id>/cancel` | 🔑 | Cancel my registration; the first waitlisted member is confirmed in the same transaction. Not for the host | FR-15 |
| ![POST][post] | `/events/<event_id>/participants/<user_id>/remove` | 🎲 | The host deletes a registration before the game night; a freed seat goes to the first in the queue | FR-16 |
| ![POST][post] | `/events/<event_id>/participants/<user_id>/attendance` | 🎲 | The host marks a confirmed participant as attended or no-show, after the game night has started | FR-16 |
| ![POST][post] | `/events/<event_id>/games/offer` | 🔑 | Offer one of my copies. The host's copies are approved at once, an attendee's copy is pending | FR-13 |
| ![POST][post] | `/events/<event_id>/games/<item_id>/approve` | 🎲 | The host approves an offered copy | FR-13 |
| ![POST][post] | `/events/<event_id>/games/<item_id>/reject` | 🎲 | The host rejects an offered copy | FR-13 |
| ![POST][post] | `/events/<event_id>/games/<item_id>/delete` | 🎲 | The host or the owner takes an offer back | FR-13 |


## What a refused request looks like

| Situation | Answer |
|---|---|
| Not logged in, page needs a login | Redirect to the login page with the message "Please log in first." |
| Logged in, page needs an admin | `403 Forbidden` |
| Editing or deleting a play of someone else | `403 Forbidden` |
| Recording a play without having been at the event | Redirect to the event page with a warning |
| A game, play or event that does not exist | `404 Not Found` |
| A form that breaks a rule | The same form again, with what was typed and the reason |

## Development login: `dev`

| Method | URL | Access | What it does |
|---|---|:---:|---|
| ![GET][get] ![POST][post] | `/dev/login-as` | 🌐 | Pick a user from a list and log in as that user. No password |
| ![GET][get] | `/dev/logout` | 🌐 | Log out |

> [!WARNING]
> The `dev` blueprint exists only so that the other areas can be developed before the real login is ready.
> It is removed when the `auth` blueprint is merged.

## Coming with Milestone 3

| Blueprint | Pages | Requirements | Owner | Issues |
|---|---|---|---|---|
| `auth` | Register, log in, log out, profile view and edit, change password, delete account | FR-01 – FR-03 | ![Harun](https://img.shields.io/badge/Harun-4263EB?style=flat-square) | #9 – #12 |
| `admin` | User list, suspend and role change, monthly report | FR-04 · Q-01, Q-02 | ![Harun](https://img.shields.io/badge/Harun-4263EB?style=flat-square) | #13, #14 |
| `events` | Venue list, create, edit and delete; create, edit and cancel an event; upcoming events with filters; venue popularity | FR-09 – FR-12 · Q-04, Q-05 | ![Muhammet](https://img.shields.io/badge/Muhammet-F08C00?style=flat-square) | #22 – #26 |


This page is updated in the same pull request that adds a route.

[get]: https://img.shields.io/badge/GET-1971C2?style=flat-square
[post]: https://img.shields.io/badge/POST-F08C00?style=flat-square
