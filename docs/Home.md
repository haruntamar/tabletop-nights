# 🎲 TableTop Nights documentation

TableTop Nights is a web application for board game communities: a shared game catalog, personal
collections, game nights with seat limits and waitlists, and a record of every game played. It is the
BBF 302E Database Systems term project (Fall 2026) of team ASLANLAR, built with Flask on PostgreSQL 16
using hand-written SQL only.

## Pages

| Page | Read it when you want to |
|---|---|
| 🚀 [Getting started](Getting-Started.md) | install the project, load the sample data and run it, or fix a setup problem |
| 🏗️ [Architecture](Architecture.md) | understand how a request travels from the browser to PostgreSQL, or add a new feature area |
| 🗄️ [Database schema](Database-Schema.md) | look up a table, a constraint, a delete rule, the capacity trigger or the sample data |
| 🔎 [SQL queries](SQL-Queries.md) | find a complex query (Q-01 – Q-09) or the SQL behind a functional requirement |
| 🧭 [Routes](Routes.md) | see every URL of the application and who may open it |
| 👥 [Team and workflow](Team-and-Workflow.md) | know who owns what, how branches and pull requests work, and the AI usage rules |

## The project at a glance

| | |
|---|---|
| **Database** | PostgreSQL 16 · 13 tables · CHECK / UNIQUE / foreign-key constraints · one trigger · 8 secondary indexes |
| **Application** | Python 3.11+ · Flask 3.1 · one blueprint per feature area · Jinja2 and Bootstrap 5 |
| **Data access** | psycopg2 with raw, parameterized SQL. No ORM, no query builder |
| **Sample data** | 100 users, 118 real games, 200 events, about 2,000 registrations, about 400 recorded plays |
| **Requirements** | 20 functional requirements (FR-01 – FR-20) and 9 complex queries (Q-01 – Q-09) |

## Status

| Area | Owner | SQL | Pages |
|---|---|---|---|
| Accounts and admin | Harun Yahya Tamar | ✅ | 🚧 |
| Catalog and collections | Osman Nurullah Okutan | ✅ | ✅ |
| Venues and events | Muhammet Böler | ✅ | 🚧 |
| Registrations and event games | Ahmet Arif Akçay | ✅ | 🚧 |
| Plays and reviews | Efe Bekteş | ✅ | 🚧 |

Milestone 3 (working application) is due on 11 December 2026 and Milestone 4 (demo and documentation) on
22 December 2026. The work plan with owners and target dates is in [PLAN.md](../PLAN.md).

## Course documents

- [Milestone 1: project proposal](milestones/milestone1.pdf) (functional requirements FR-01 – FR-20)
- [Milestone 2: database design report](milestones/BBF302E_Milestone2_ASLANLAR.pdf) (ER diagram,
  relational schema, CRUD and query plan)
