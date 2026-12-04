# 👥 Team and workflow

Team ASLANLAR, BBF 302E Database Systems, Fall 2026. This page is a summary. The binding rules are in
[CONTRIBUTING.md](../CONTRIBUTING.md), [AGENTS.md](../AGENTS.md) and [AI_USAGE.md](../AI_USAGE.md).

## Who owns what

| Member | Area | Tables | Code |
|---|---|---|---|
| **Harun Yahya Tamar** (leader) | Accounts and admin | users, user_profiles | `app/auth/`, `app/admin/`, `sql/harun_accounts.sql`, `db/schema.sql` |
| **Osman Nurullah Okutan** | Catalog and collections | games, categories, game_categories, collection_items | `app/catalog/`, `app/collection/`, `sql/osman_catalog.sql`, `db/data/` |
| **Muhammet Böler** | Venues and events | venues, events | `app/events/`, `sql/muhammet_events.sql` |
| **Ahmet Arif Akçay** | Registrations and event games | event_registrations, event_games | `app/registrations/`, `sql/ahmet_registrations.sql` |
| **Efe Bekteş** | Plays and reviews | play_sessions, play_results, game_reviews | `app/plays/`, `sql/efe_plays.sql`, `db/seed.py` |

Shared files (`app/__init__.py`, `app/db.py`, `app/auth_helpers.py`, `app/templates/base.html`,
`README.md`, `.github/`, `AGENTS.md`) change only through a `chore/` branch that another member reviews.

## Course rules that are never broken

1. **Raw SQL only.** No ORM and no query builder. psycopg2 with parameterized queries.
2. **PostgreSQL only.** SQLite is not allowed, not even for tests.
3. **The schema follows the Milestone 2 report.** Changing a table, column or constraint is a team
   decision, and `db/schema.sql`, `db/seed.py` and the README change in the same pull request.
4. **Everyone commits his own work** from his own GitHub account.

## Branches

| Branch | Use |
|---|---|
| `main` | Always runs. Changed only through pull requests |
| `part/<area>-<name>` | One per member for his own features, for example `part/plays-efe`. Never deleted |
| `chore/<topic>` | Shared files: setup, CI, guides, documentation |
| `fix/<topic>` | A bug fix in someone's area, reviewed by the owner |

```mermaid
gitGraph
    commit id: "schema + seed"
    branch "part/plays-efe"
    checkout "part/plays-efe"
    commit id: "record a play"
    commit id: "game statistics"
    checkout main
    branch "chore/docs"
    commit id: "update guides"
    checkout main
    merge "chore/docs"
    checkout "part/plays-efe"
    merge main id: "bring in main"
    commit id: "reviews"
    checkout main
    merge "part/plays-efe" id: "pull request"
```

## From idea to `main`

```mermaid
flowchart LR
    A["Fetch and merge<br/>origin/main"] --> B["Commit small steps<br/>on your branch"]
    B --> C["Seed, run the app,<br/>run pytest"]
    C --> D["Open a pull request<br/>fill in the template"]
    D --> E{"CI green and<br/>owner approved?"}
    E -- no --> B
    E -- yes --> F["Merge into main<br/>keep the branch"]
```

Before every pull request:

```powershell
python db/seed.py      # schema and seed still load
python run.py          # open the pages you changed
python -m pytest       # smoke tests
```

A pull request needs one review from another member, and the owner of every touched area must approve
(`.github/CODEOWNERS`).

## AI tools

AI tools are allowed and must be visible.

- Commits carry **no** AI author lines. The commit author is the team member.
- The pull request names the tool, what it generated and what the member changed.
- Every member logs his token usage weekly in his own file in [`ai-usage/`](../ai-usage).
- You must be able to explain every line you commit. The TA asks each member about his own part.

## Milestones

| Milestone | Deliverable | Date |
|---|---|---|
| 1 | [Project proposal](milestones/milestone1.pdf) | submitted |
| 2 | [Database design report](milestones/BBF302E_Milestone2_ASLANLAR.pdf) | submitted |
| 3 | Working application | 11 December 2026, 23:59 |
| 4 | Demo and documentation | 22 December 2026 |

Target dates of each member for Milestone 3: [PLAN.md](../PLAN.md).
