# 👥 Team and workflow

Team ASLANLAR, BBF 302E Database Systems, Fall 2026. This page is a summary. The binding rules are in
[CONTRIBUTING.md](../.github/CONTRIBUTING.md), [AGENTS.md](../AGENTS.md) and [AI usage reporting](ai-usage/README.md).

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
| **Harun Yahya Tamar** (leader) | ![Accounts](https://img.shields.io/badge/Accounts_and_admin-4263EB?style=flat-square) | users, user_profiles | `app/auth/`, `app/admin/`, `db/sql/harun_accounts.sql`, `db/schema.sql` |
| **Osman Nurullah Okutan** | ![Catalog](https://img.shields.io/badge/Catalog_and_collections-0CA678?style=flat-square) | games, categories, game_categories, collection_items | `app/catalog/`, `app/collection/`, `db/sql/osman_catalog.sql`, `db/data/` |
| **Muhammet Böler** | ![Events](https://img.shields.io/badge/Venues_and_events-F08C00?style=flat-square) | venues, events | `app/events/`, `db/sql/muhammet_events.sql` |
| **Ahmet Arif Akçay** | ![Registrations](https://img.shields.io/badge/Registrations_and_event_games-9C36B5?style=flat-square) | event_registrations, event_games | `app/registrations/`, `db/sql/ahmet_registrations.sql` |
| **Efe Bekteş** | ![Plays](https://img.shields.io/badge/Plays_and_reviews-E03131?style=flat-square) | play_sessions, play_results, game_reviews | `app/plays/`, `db/sql/efe_plays.sql`, `db/seed.py` |

`.github/CODEOWNERS` encodes this table, so GitHub asks the right person to review every pull request.

## Contributions

What each member has delivered to `main`, by merged pull request, and what he is working on now. The list
is by deliverable, not by number of commits: a pull request is listed under the member who opened it.

| Member | Delivered (merged) | In progress |
|---|---|---|
| **Harun Yahya Tamar** · leader<br/>[tamar24@itu.edu.tr](mailto:tamar24@itu.edu.tr) | Repository setup and the Milestone 1 and 2 documents · [#6][pr6] database schema (13 tables, constraints, capacity trigger, indexes), account CRUD, Q-01, Q-02 · reviews and merges pull requests · [#79][pr79] the accounts and admin pages (registering, logging in and out, profile and password, account deletion, member management with Q-01, the monthly report Q-02), test scenarios FR-01 – FR-04, the development login removed | CSRF protection (issue #15) · his Milestone 3 report section (issue #38) · Milestone 3 submission (issue #43) |
| **Osman Nurullah Okutan**<br/>[okutano24@itu.edu.tr](mailto:okutano24@itu.edu.tr) | [#1][pr1] Flask application skeleton, game catalog with search (Q-03), collections · [#2][pr2] team rules, AI usage reporting, pull request template, CI · [#3][pr3] CI fix · [#8][pr8] CODEOWNERS for all members · [#45][pr45] work plan as issues and project board · [#46][pr46] dev helper · [#68][pr68] category management, a catalog of 519 games, guest visibility, form errors under their field and the 360 px layout, the trigram index for the name search, test scenarios FR-05 – FR-08, his Milestone 3 report section | All his issues are closed |
| **Muhammet Böler**<br/>[boler24@itu.edu.tr](mailto:boler24@itu.edu.tr) | [#4][pr4] venue and event CRUD in SQL, capacity trigger demonstration, Q-04, Q-05 · [#81][pr81] the venue and game night pages (venues, creating a game night with the host's registration, editing, cancelling and deleting it, upcoming game nights with filters and free seats Q-04, venue popularity Q-05), tests, test scenarios FR-09 – FR-12 · [#82][pr82] the conflict markers removed from the scenario file | His Milestone 3 report section (issue #40) · closing #22 – #26 and #72, which #81 did not close |
| **Ahmet Arif Akçay**<br/>[akcaya24@itu.edu.tr](mailto:akcaya24@itu.edu.tr) | [#7][pr7] registration and waitlist transactions with row locking, event games, Q-06, Q-07 · the registrations pages (seats and waitlist, registering and cancelling with promotion, the participant list with attendance, brought games) on 6 December and the test scenarios FR-13 – FR-16 on 7 December, both committed directly to `main` | His Milestone 3 report section (issue #41) · closing #27 – #30 |
| **Efe Bekteş**<br/>[bektes23@itu.edu.tr](mailto:bektes23@itu.edu.tr) | [#5][pr5] seed script with consistent sample data, play and review CRUD, Q-08, Q-09 · [#47][pr47], [#48][pr48] plays, dashboard, game statistics and review pages with tests, seed of 500+ plays · [#53][pr53] play statistics on the catalog page · [#54][pr54], [#55][pr55] SQL convention and `queries.py` modules for every blueprint · [#56][pr56], [#58][pr58] test scenario file, drafts for the other areas, and a test that runs its SQL · [#57][pr57], [#59][pr59], [#60][pr60] report section with screenshots, daytime event hours in the seed · [#49][pr49], [#50][pr50] README and documentation pages · [#51][pr51] citation file and this table · [#52][pr52] repository layout · [#61][pr61] dev script fix · [#62][pr62], [#63][pr63] final pass over every file · [#64][pr64] the theme of the application and the home page drawn from live data · [#65][pr65], [#66][pr66], [#67][pr67] the README front page, the screenshot workflow and real screenshots · [#69][pr69] polish after the screenshots · [#70][pr70] report numbers and this table · [#74][pr74] one name for each thing, the glossary and squircle corners · [#75][pr75] AI usage by week, day and model · [#76][pr76] every screenshot in the README · [#77][pr77], [#78][pr78] the Milestone 3 template · [#80][pr80] the Milestone 3 report filled from the repository with psql and Flask evidence, the test scenarios FR-13 – FR-16 checked by CI, `main` merged with #79 and #81, test scenarios complete (issue #36) | Milestone 4 demonstration (22 December) |

> [!NOTE]
> AI tools were used in this project and are reported, not hidden: every pull request names the tool and
> what it generated, and each member keeps a log in [`docs/ai-usage/`](ai-usage). The commit author is always
> the member who is responsible for the change and can explain it.

To cite the project, use [`CITATION.cff`](../CITATION.cff) in the repository root, or **Cite this
repository** on the GitHub page.

[pr1]: https://github.com/haruntamar/tabletop-nights/pull/1
[pr2]: https://github.com/haruntamar/tabletop-nights/pull/2
[pr3]: https://github.com/haruntamar/tabletop-nights/pull/3
[pr4]: https://github.com/haruntamar/tabletop-nights/pull/4
[pr5]: https://github.com/haruntamar/tabletop-nights/pull/5
[pr6]: https://github.com/haruntamar/tabletop-nights/pull/6
[pr7]: https://github.com/haruntamar/tabletop-nights/pull/7
[pr8]: https://github.com/haruntamar/tabletop-nights/pull/8
[pr45]: https://github.com/haruntamar/tabletop-nights/pull/45
[pr46]: https://github.com/haruntamar/tabletop-nights/pull/46
[pr47]: https://github.com/haruntamar/tabletop-nights/pull/47
[pr48]: https://github.com/haruntamar/tabletop-nights/pull/48
[pr49]: https://github.com/haruntamar/tabletop-nights/pull/49
[pr50]: https://github.com/haruntamar/tabletop-nights/pull/50
[pr51]: https://github.com/haruntamar/tabletop-nights/pull/51
[pr52]: https://github.com/haruntamar/tabletop-nights/pull/52
[pr53]: https://github.com/haruntamar/tabletop-nights/pull/53
[pr54]: https://github.com/haruntamar/tabletop-nights/pull/54
[pr55]: https://github.com/haruntamar/tabletop-nights/pull/55
[pr56]: https://github.com/haruntamar/tabletop-nights/pull/56
[pr57]: https://github.com/haruntamar/tabletop-nights/pull/57
[pr58]: https://github.com/haruntamar/tabletop-nights/pull/58
[pr59]: https://github.com/haruntamar/tabletop-nights/pull/59
[pr60]: https://github.com/haruntamar/tabletop-nights/pull/60
[pr61]: https://github.com/haruntamar/tabletop-nights/pull/61
[pr62]: https://github.com/haruntamar/tabletop-nights/pull/62
[pr63]: https://github.com/haruntamar/tabletop-nights/pull/63
[pr64]: https://github.com/haruntamar/tabletop-nights/pull/64
[pr65]: https://github.com/haruntamar/tabletop-nights/pull/65
[pr66]: https://github.com/haruntamar/tabletop-nights/pull/66
[pr67]: https://github.com/haruntamar/tabletop-nights/pull/67
[pr68]: https://github.com/haruntamar/tabletop-nights/pull/68
[pr69]: https://github.com/haruntamar/tabletop-nights/pull/69
[pr70]: https://github.com/haruntamar/tabletop-nights/pull/70
[pr74]: https://github.com/haruntamar/tabletop-nights/pull/74
[pr75]: https://github.com/haruntamar/tabletop-nights/pull/75
[pr76]: https://github.com/haruntamar/tabletop-nights/pull/76
[pr77]: https://github.com/haruntamar/tabletop-nights/pull/77
[pr78]: https://github.com/haruntamar/tabletop-nights/pull/78
[pr79]: https://github.com/haruntamar/tabletop-nights/pull/79
[pr80]: https://github.com/haruntamar/tabletop-nights/pull/80
[pr81]: https://github.com/haruntamar/tabletop-nights/pull/81
[pr82]: https://github.com/haruntamar/tabletop-nights/pull/82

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
python -m app          # open the pages you changed
python -m pytest       # tests
```

> [!TIP]
> `scripts\dev seed`, `scripts\dev start` and `scripts\dev test` do the same on Windows; `./scripts/dev.sh` on macOS / Linux.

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
    W --> L["Weekly row in<br/>docs/ai-usage/‹name›.md<br/>with token counts"]:::shared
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

Each box is the target date of an area in [PLAN.md](PLAN.md), where every task is listed with its issue
number. Login comes first because the other pages use the logged-in user; events come before
registrations because those pages link from the event page.
