"""Data access for the TEMPORARY development login. Removed together with the dev blueprint."""

from ..db import query_all

# Active users, admins first, for the "log in as" list.
LOGIN_CANDIDATES_SQL = """
SELECT u.user_id, u.username, u.role, p.display_name
FROM users u JOIN user_profiles p ON p.user_id = u.user_id
WHERE u.is_active
ORDER BY (u.role = 'admin') DESC, u.username
LIMIT %s
"""


def login_candidates(limit=40):
    return query_all(LOGIN_CANDIDATES_SQL, (limit,))
