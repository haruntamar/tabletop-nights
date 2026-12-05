# TableTop Nights documentation

<img src="assets/hero.svg" width="100%"
     alt="TableTop Nights. Fill the table. Remember who won. A board game community on PostgreSQL 16 with 13 tables and 9 complex queries in hand-written SQL.">

TableTop Nights is a web application for board game communities: a shared game catalog, personal
collections, game nights with seat limits and waitlists, and a record of every game played. It is the
BBF 302E Database Systems term project (Fall 2026) of team ASLANLAR, built with Flask on PostgreSQL 16
using hand-written SQL only.

## The home page at a glance

<img src="assets/showcase.svg" width="100%"
     alt="An illustration of the home page: game nights as round tables with one dot per seat, the most played games as a board of nineteen hexagons, a calendar of plays, the SQL statement behind a section, and a die that draws a random game.">

An illustration; the README shows screenshots of the running application.

## Find your page

Start from what you want to know.

```mermaid
flowchart LR
    Q1(["I want to run it"]):::shared --> P1["🚀 Getting started"]:::shared
    Q2(["I want to understand<br/>the code"]):::shared --> P2["🧱 Architecture"]:::shared
    Q2 --> P6["🧭 Routes"]:::shared
    Q3(["I want to understand<br/>the database"]):::shared --> P3["💾 Database schema"]:::db
    Q3 --> P4["🎫 Registrations<br/>and waitlist"]:::regs
    Q3 --> P5["🔎 SQL queries"]:::db
    Q4(["I want to contribute"]):::shared --> P7["👥 Team and workflow"]:::shared
    Q4 --> P8["✅ Test scenarios"]:::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

| Page | The question it answers | Best element on the page |
|---|---|---|
| 🚀 [Getting started](Getting-Started.md) | How do I install and run it, and what do I do when setup fails? | Troubleshooting by error message |
| 🧱 [Architecture](Architecture.md) | How does a request travel from the browser to PostgreSQL and back? | The request sequence with its transaction |
| 💾 [Database schema](Database-Schema.md) | Which tables, constraints and delete rules exist, and why? | What happens when a user is deleted |
| 🎫 [Registrations and waitlist](Registrations-and-Waitlist.md) | How can an event never be overbooked, and who gets a freed seat? | Two people racing for the last seat |
| 🔎 [SQL queries](SQL-Queries.md) | What do Q-01 – Q-09 compute, and with which SQL techniques? | Query × table matrix |
| 🧭 [Routes](Routes.md) | Which URLs exist, and who may open them? | The site map by access level |
| 👥 [Team and workflow](Team-and-Workflow.md) | Who owns what, and how does a change reach `main`? | From issue to merged pull request |
| ✅ [Test scenarios](test-scenarios.md) | How is each functional requirement checked by hand? | Step-by-step scenarios with SQL checks |

## One palette, five areas

Colour always means the feature area, and each area has one owner. A box in any diagram tells you whose
code or table it is.

| Colour | Area | Owner | Tables |
|---|---|---|---|
| ![blue](https://img.shields.io/badge/_-4263EB?style=flat-square) | Accounts and admin | Harun Yahya Tamar | users, user_profiles |
| ![green](https://img.shields.io/badge/_-0CA678?style=flat-square) | Catalog and collections | Osman Nurullah Okutan | games, categories, game_categories, collection_items |
| ![orange](https://img.shields.io/badge/_-F08C00?style=flat-square) | Venues and events | Muhammet Böler | venues, events |
| ![purple](https://img.shields.io/badge/_-9C36B5?style=flat-square) | Registrations and event games | Ahmet Arif Akçay | event_registrations, event_games |
| ![red](https://img.shields.io/badge/_-E03131?style=flat-square) | Plays and reviews | Efe Bekteş | play_sessions, play_results, game_reviews |
| ![grey](https://img.shields.io/badge/_-868E96?style=flat-square) | Shared code | everyone, through `chore/` branches | |
| ![light blue](https://img.shields.io/badge/_-1971C2?style=flat-square) | The database itself | | |

## The project at a glance

| | |
|---|---|
| **Database** | PostgreSQL 16 · 13 tables · CHECK / UNIQUE / foreign-key constraints · one trigger · 8 secondary indexes |
| **Application** | Python 3.11+ · Flask 3.1 · one blueprint per feature area · Jinja2 and Bootstrap 5 |
| **Data access** | psycopg2 with raw, parameterized SQL. No ORM, no query builder |
| **Sample data** | 100 users, 519 real games, 200 events, about 1,650 registrations, about 550 recorded plays |
| **Requirements** | 20 functional requirements (FR-01 – FR-20) and 9 complex queries (Q-01 – Q-09) |

## Status

| Area | Owner | SQL | Pages | Open issues |
|---|---|:---:|:---:|---|
| Catalog and collections | Osman Nurullah Okutan | ![done][done] | ![live][live] | #16 – #21 |
| Plays and reviews | Efe Bekteş | ![done][done] | ![live][live] | #36 (waits for the other areas' test scenarios) |
| Accounts and admin | Harun Yahya Tamar | ![done][done] | ![in progress][building] | #9 – #15 |
| Venues and events | Muhammet Böler | ![done][done] | ![in progress][building] | #22 – #26 |
| Registrations and event games | Ahmet Arif Akçay | ![done][done] | ![in progress][building] | #27 – #30 |

Milestone 3 (working application) is due on 11 December 2026 and Milestone 4 (demo and documentation) on
22 December 2026. The work plan with owners and target dates is in [PLAN.md](PLAN.md).

[done]: https://img.shields.io/badge/done-2F9E44?style=flat-square
[live]: https://img.shields.io/badge/live-2F9E44?style=flat-square
[building]: https://img.shields.io/badge/in_progress-F08C00?style=flat-square

## Course documents

- [Milestone 1: project proposal](milestones/milestone1.pdf) (functional requirements FR-01 – FR-20)
- [Milestone 2: database design report](milestones/BBF302E_Milestone2_ASLANLAR.pdf) (ER diagram,
  relational schema, CRUD and query plan)
