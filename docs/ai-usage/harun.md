# AI usage log: Harun Yahya Tamar

Report only sessions for this project. See [the reporting rules](README.md).

| Week (Monday) | Tool | Input tokens | Output tokens | Total tokens | Source | Notes |
|---|---|---|---|---|---|---|
| 2026-11-30 | Claude (team draft) | – | – | – | shared team draft (see Osman's log) | Initial draft of `db/schema.sql` and `sql/harun_accounts.sql` (account CRUD, Q-01, Q-02); reviewed by Harun |
| 2026-11-30 | Antigravity (Gemini) | – | – | – | no local token counter | Reviewing repository rules/docs, checking `db/schema.sql` and `sql/harun_accounts.sql`, branch/commit/PR setup |
| 2026-12-07 | Antigravity (Gemini) | – | – | – | no local token counter | Implemented `app/auth/` (FR-01–FR-03) and `app/admin/` (FR-04, Q-01, Q-02) blueprints & templates, removed `/dev/login-as`, completed FR-01–FR-04 in `docs/test-scenarios.md` (#71), added `tests/test_accounts.py` |
| 2026-12-12 | Antigravity (Gemini) | – | – | – | no local token counter | Implemented waitlist promotion on account deletion (#88) in `app/auth/queries.py` + test in `tests/test_accounts.py`, wrote Milestone 3 own report section `docs/milestone3/harun.md` (#38) |
| 2026-12-21 | Antigravity (Gemini) | – | – | – | no local token counter | Addressed Milestone 3 grading feedback: added experience-level check on event registration (#27) and comprehensive `tests/test_registrations.py` covering FR-13–FR-16 |