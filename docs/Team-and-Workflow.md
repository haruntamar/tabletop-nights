# 👥 Team and workflow

Team ASLANLAR, BBF 302E Database Systems, Fall 2026. This page is a summary. The binding rules are in
[CONTRIBUTING.md](../CONTRIBUTING.md), [AGENTS.md](../AGENTS.md) and [AI_USAGE.md](../AI_USAGE.md).

## Who owns what

Five members, five areas, and a shared core that nobody changes alone.

```mermaid
flowchart TB
    subgraph SHARED["Shared: changed only through a chore/ branch that another member reviews"]
        direction LR
        S1["app/__init__.py"]:::shared
        S2["app/db.py"]:::shared
        S3["app/auth_helpers.py"]:::shared
        S4["templates/base.html"]:::shared
        S5["README.md · AGENTS.md"]:::shared
        S6[".github/"]:::shared
    end

    H["<b>Harun Yahya Tamar</b> · leader<br/>app/auth/ · app/admin/<br/>users, user_profiles<br/>db/schema.sql"]:::accounts
    O["<b>Osman Nurullah Okutan</b><br/>app/catalog/ · app/collection/<br/>games, categories,<br/>game_categories, collection_items"]:::catalog
    M["<b>Muhammet Böler</b><br/>app/events/<br/>venues, events"]:::events
    A["<b>Ahmet Arif Akçay</b><br/>app/registrations/<br/>event_registrations, event_games"]:::regs
    E["<b>Efe Bekteş</b><br/>app/plays/<br/>play_sessions, play_results,<br/>game_reviews · db/seed.py"]:::plays

    H --- SHARED
    O --- SHARED
    M --- SHARED
    A --- SHARED
    E --- SHARED

    style SHARED fill:none,stroke:#868E96,stroke-dasharray:5 4
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

| Member | Area | Tables | Code |
|---|---|---|---|
| **Harun Yahya Tamar** (leader) | ![Accounts](https://img.shields.io/badge/Accounts_and_admin-4263EB?style=flat-square) | users, user_profiles | `app/auth/`, `app/admin/`, `sql/harun_accounts.sql`, `db/schema.sql` |
| **Osman Nurullah Okutan** | ![Catalog](https://img.shields.io/badge/Catalog_and_collections-0CA678?style=flat-square) | games, categories, game_categories, collection_items | `app/catalog/`, `app/collection/`, `sql/osman_catalog.sql`, `db/data/` |
| **Muhammet Böler** | ![Events](https://img.shields.io/badge/Venues_and_events-F08C00?style=flat-square) | venues, events | `app/events/`, `sql/muhammet_events.sql` |
| **Ahmet Arif Akçay** | ![Registrations](https://img.shields.io/badge/Registrations_and_event_games-9C36B5?style=flat-square) | event_registrations, event_games | `app/registrations/`, `sql/ahmet_registrations.sql` |
| **Efe Bekteş** | ![Plays](https://img.shields.io/badge/Plays_and_reviews-E03131?style=flat-square) | play_sessions, play_results, game_reviews | `app/plays/`, `sql/efe_plays.sql`, `db/seed.py` |

`.github/CODEOWNERS` encodes this table, so GitHub asks the right person to review every pull request.

## Course rules that are never broken

> [!CAUTION]
> 1. **Raw SQL only.** No ORM and no query builder. psycopg2 with parameterized queries.
> 2. **PostgreSQL only.** SQLite is not allowed, not even for tests.
> 3. **The schema follows the Milestone 2 report.** Changing a table, column or constraint is a team
>    decision, and `db/schema.sql`, `db/seed.py` and the README change in the same pull request.
> 4. **Everyone commits his own work** from his own GitHub account.

## Branches

| Branch | Use | Lifetime |
|---|---|---|
| `main` | Always runs. Changed only through pull requests | permanent |
| `part/<area>-<name>` | One per member for his own features, for example `part/plays-efe` | never deleted |
| `chore/<topic>` | Shared files: setup, CI, guides, documentation | until merged |
| `fix/<topic>` | A bug fix in someone's area, reviewed by the owner | until merged |

How the plays area reached `main`: the feature on the member's branch, the shared-file changes on a
separate `chore/` branch built on top of it.

```mermaid
%%{init: {'themeVariables': {'git0': '#868E96', 'git1': '#E03131', 'git2': '#1971C2'}}}%%
gitGraph
    commit id: "schema + seed"
    branch "part/plays-efe"
    checkout "part/plays-efe"
    commit id: "seed: 500+ plays"
    commit id: "plays blueprint"
    commit id: "test scenarios"
    checkout main
    commit id: "dev helper"
    checkout "part/plays-efe"
    merge main id: "bring in main"
    branch "chore/plays-wiring"
    checkout "chore/plays-wiring"
    commit id: "register blueprint"
    commit id: "tests"
    checkout main
    merge "part/plays-efe" id: "PR 47"
    merge "chore/plays-wiring" id: "PR 48"
```

## From an issue to `main`

Every task is a GitHub issue with an owner, labels and a milestone. A pull request closes it.

```mermaid
flowchart LR
    I(["Issue<br/>owner, area, milestone"]):::shared --> B["Branch<br/>merge origin/main first"]:::shared
    B --> C["Small commits<br/>what changed and why"]:::shared
    C --> L["Locally: seed,<br/>open the pages, pytest"]:::shared
    L --> PR["Pull request<br/>Closes #issue · AI usage"]:::shared
    PR --> CI{"CI green?"}:::db
    CI -- no --> C
    CI -- yes --> RV{"Owner of the<br/>touched area approved?"}:::shared
    RV -- "changes requested" --> C
    RV -- yes --> M(["Merge into main<br/>issue closes, board moves to Done"]):::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

Before every pull request:

```powershell
python db/seed.py      # schema and seed still load
python run.py          # open the pages you changed
python -m pytest       # tests
```

> [!TIP]
> `.\dev seed`, `.\dev start` and `.\dev test` do the same on Windows; `./scripts/dev.sh` on macOS / Linux.

A pull request needs one review from another member, and the owner of every touched area must approve.

<details>
<summary><b>What the pull request template asks for</b></summary>

- `Closes #<issue>`, one line per issue the pull request finishes.
- What changed and how it was checked (page, SQL output, screenshot).
- A checklist: raw SQL only; changes inside the own area or reviewed by the owner; seed and app run;
  schema changes agreed; AI usage described and tokens logged.
- AI usage: the tool, what it generated, what the member changed.

</details>

## AI tools

AI tools are allowed and must be visible.

```mermaid
flowchart LR
    W["Work with an AI tool"]:::shared --> C["Commit as yourself<br/>no AI author lines"]:::shared
    C --> P["Pull request names the tool,<br/>the generated parts<br/>and your own changes"]:::shared
    W --> L["Weekly row in<br/>ai-usage/‹name›.md<br/>with token counts"]:::shared
    P --> R(["Milestone report:<br/>own AI usage summary"]):::shared
    L --> R
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

> [!IMPORTANT]
> You must be able to explain every line you commit. The TA asks each member about his own part.

## Milestones

```mermaid
flowchart LR
    M1(["✅ Milestone 1<br/>proposal"]):::shared --> M2(["✅ Milestone 2<br/>database design"]):::shared
    M2 --> P["✅ 4 Dec<br/>plays, statistics, reviews"]:::plays
    P --> D6["6 – 7 Dec<br/>login, profile, admin"]:::accounts
    D6 --> D8a["8 Dec<br/>venues and events"]:::events
    D8a --> D8b["8 Dec<br/>categories, 500 games"]:::catalog
    D8b --> D9["9 Dec<br/>registrations, waitlist"]:::regs
    D9 --> D10["10 Dec<br/>report sections, final check"]:::shared
    D10 --> M3(["11 Dec, 23:59<br/>Milestone 3: working app"]):::shared
    M3 --> M4(["22 Dec<br/>Milestone 4: demo"]):::shared
    classDef accounts fill:#DBE4FF,stroke:#4263EB,color:#1A1B1E,stroke-width:1.5px
    classDef catalog fill:#C3FAE8,stroke:#0CA678,color:#1A1B1E,stroke-width:1.5px
    classDef events fill:#FFE8CC,stroke:#F08C00,color:#1A1B1E,stroke-width:1.5px
    classDef regs fill:#F3D9FA,stroke:#9C36B5,color:#1A1B1E,stroke-width:1.5px
    classDef plays fill:#FFE3E3,stroke:#E03131,color:#1A1B1E,stroke-width:1.5px
    classDef shared fill:#E9ECEF,stroke:#868E96,color:#1A1B1E,stroke-width:1.5px
    classDef db fill:#D0EBFF,stroke:#1971C2,color:#1A1B1E,stroke-width:1.5px
```

Each box is the target date of an area in [PLAN.md](../PLAN.md), where every task is listed with its issue
number. Login comes first because the other pages use the logged-in user; events come before
registrations because those pages link from the event page.
