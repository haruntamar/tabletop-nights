# Contributing

## Workflow

1. Every piece of work has an issue (PLAN.md lists them). Pick yours, or open one with the *Task* or *Bug*
   template, and move it to *In Progress* on the project board when you start.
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
python run.py          # open the pages you changed
python -m pytest       # smoke tests
```

Run your own `sql/<name>_*.sql` file if you changed it:

```powershell
cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < sql\<file>.sql"
```

## AI tools

AI tools are allowed but must be visible: describe them in the pull request and log tokens every week
([AI_USAGE.md](AI_USAGE.md)). You must be able to explain every line you commit; the TA asks each member
about his own part.
