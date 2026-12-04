# CLAUDE.md

@AGENTS.md

AGENTS.md above is the single source of truth for this repository. Everything in it applies to you.

## Claude Code specifics

- Raw SQL with psycopg2 only. If a task seems to need an ORM, stop and ask.
- Work only on your human's branch (`part/<area>-<name>`) and inside his area.
- Never run `git push`, `git merge` or anything that changes `main`.
- Commits carry no AI author lines (no `Co-Authored-By` for Claude, no "Generated with Claude Code").
- Before you finish, run the app or the SQL you changed and show the result.
- End with what you checked and what you could not check, and remind your human to log tokens (docs/ai-usage/README.md).
