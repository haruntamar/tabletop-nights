"""The SQL in docs/test-scenarios.md is real: every check runs on the seeded database, and every
query that a scenario starts from finds a row (NFR-10).

Only SELECT statements are run. Placeholders such as <event_id> are replaced by harmless values, so
those statements are checked for errors, not for their result.
"""

import re
from pathlib import Path

import pytest

from app import create_app
from app.db import query_all

SCENARIOS = Path(__file__).resolve().parent.parent / "docs" / "test-scenarios.md"
PLACEHOLDER = re.compile(r"<[a-z_ ]+>")


def sql_blocks():
    """Yield (section title, is a starting query, has placeholders, SQL text) for every ```sql block."""
    text = SCENARIOS.read_text(encoding="utf-8")
    for section in re.split(r"(?m)^(?=#{2,3} )", text):
        title = section.split("\n", 1)[0].lstrip("# ").strip()
        start_part = section.split("**Steps and expected results**")[0]
        for match in re.finditer(r"```sql\n(.*?)```", section, re.S):
            block = match.group(1)
            if re.search(r"\b(BEGIN|COMMIT|FOR UPDATE)\b", block):
                continue                      # the two-session demonstration is typed by hand
            yield title, match.start() < len(start_part), bool(PLACEHOLDER.search(block)), block


def statements(block):
    block = re.sub(r"'<[a-z_ ]+>'", "'x'", block)
    block = PLACEHOLDER.sub("1", block)
    block = re.sub(r"--[^\n]*", "", block)
    return [s.strip() for s in block.split(";") if s.strip()]


BLOCKS = list(sql_blocks())


@pytest.fixture(scope="module")
def app():
    return create_app()


def test_the_file_has_sql_checks():
    assert len(BLOCKS) >= 25
    assert {title[:5] for title, *_ in BLOCKS} >= {"FR-01", "FR-08", "FR-12", "FR-17", "FR-20"}


@pytest.mark.parametrize("title,is_start,has_placeholders,block", BLOCKS,
                         ids=[f"{t[:5].strip()}-{i}" for i, (t, *_) in enumerate(BLOCKS)])
def test_scenario_sql_runs(app, title, is_start, has_placeholders, block):
    with app.app_context():
        for sql in statements(block):
            assert re.match(r"(SELECT|WITH)\b", sql, re.I), f"only SELECT is run from the scenarios: {sql[:60]}"
            rows = query_all(sql)
            if is_start and not has_placeholders:
                assert rows, f"'{title}' cannot start: its query finds no row in the sample data"
