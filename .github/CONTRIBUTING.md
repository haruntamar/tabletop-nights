# Contributing

## Workflow

1. Every piece of work has an issue ([docs/PLAN.md](../docs/PLAN.md) lists them). Pick yours, or open one
   with the *Task* or *Bug* template, and move it to *In Progress* on the project board when you start.
2. Work on your own branch: `part/<area>-<name>` (AGENTS.md, section 6). Never commit directly to `main`.
3. Before you start and before you open a pull request, bring in the latest `main`:
   `git fetch origin` then `git merge origin/main`.
4. Commit small steps with clear messages: what changed and why (e.g. "Add event registration with waitlist").
5. Open a pull request into `main` as soon as a feature works. Fill in the template and write
   `Closes #<issue>` at the top, so the issue closes and the board card moves to *Done* when it is merged.
6. At least one other member reviews; the owner of the touched area (CODEOWNERS) must approve.
7. After the merge, keep your part branch. Do not delete it.

Each member commits his own work from his own GitHub account, with the e-mail that is registered on that
account (`git config user.email`), so the commits count as his contribution.

## Before every pull request

```powershell
python db/seed.py      # schema and seed still load
python -m app          # open the pages you changed
python -m pytest       # all tests
```

Run your own `db/sql/<name>_*.sql` file if you changed it:

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < db\sql\<file>.sql"
```

## Where the SQL lives (NFR-09)

Each blueprint keeps its SQL in `app/<feature>/queries.py`, not inside the route functions.
`app/plays/queries.py` is the reference example.

- `queries.py` holds every statement of the feature as a named constant (`GAME_STATS_SQL`) and one small
  function per operation (`game_stats(game_id)`) that runs it through `app/db.py` and returns rows.
- `__init__.py` holds the routes. A route reads the request, calls functions from `queries.py`, and renders
  a template or redirects. It contains no SQL and does not import `execute`, `query_all` or `query_one`.
- An operation that writes more than one table is one function in `queries.py` that opens a cursor on
  `get_db()`, runs the statements, commits once and rolls back on any error.
- A broken rule that the user should read about (not a participant, wrong number of players) is raised from
  `queries.py` as an exception of the feature and shown by the route as a flash message.
- Comments in `queries.py` name the requirement or query (`FR-17`, `Q-08`), so the SQL of a requirement is
  found with one search.
- Values are always parameters (`%s` / `%(name)s`). A fixed SQL fragment that several statements share may
  be put in with an f-string; user input never is.

Every existing blueprint follows this, and a new one starts with `queries.py`.
`db/sql/<member>_<area>.sql` stays as the copy that runs in `psql`.

## Test scenarios (NFR-10)

`docs/test-scenarios.md` has one manual scenario for every functional requirement (FR-01 – FR-20): the
starting point, the steps and the expected result. Each member owns the scenarios of his own
requirements and updates them in the pull request that changes the behaviour. `tests/test_scenarios.py`
runs the SQL of the file in CI, so a query in a scenario must work on the sample data.

## AI tools

AI tools are allowed but must be visible: describe them in the pull request and log tokens every week
([AI usage reporting](../docs/ai-usage/README.md)). You must be able to explain every line you commit;
the TA asks each member about his own part.
