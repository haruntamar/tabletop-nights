"""Tests for app-wide CSRF protection (Harun Yahya Tamar — NFR-02, issue #15).

Runs with WTF_CSRF_ENABLED=True (the default) to prove that POST requests without a valid
token are rejected with 400 and that every POST form in app/templates includes the token.
"""

import re
from pathlib import Path

import pytest

from app import create_app

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "templates"
POST_FORM_RE = re.compile(r"<form\b[^>]*\bmethod=[\"']post[\"'][^>]*>(.*?)</form>", re.I | re.S)
TOKEN_INPUT_RE = re.compile(r'name="csrf_token"\s+value="([^"]+)"')


@pytest.fixture
def client():
    app = create_app()
    assert app.config["WTF_CSRF_ENABLED"] is True
    return app.test_client()


def test_every_post_form_sends_csrf_token():
    checked = 0
    for path in sorted(TEMPLATES.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        for match in POST_FORM_RE.finditer(text):
            checked += 1
            assert "csrf_token" in match.group(1), f"POST form missing csrf_token in {path}"
    assert checked >= 20


def test_post_without_token_is_rejected(client):
    res = client.post("/auth/login", data={"identifier": "demo", "password": "demo123"})
    assert res.status_code == 400


def test_post_with_invalid_token_is_rejected(client):
    client.get("/auth/login")
    res = client.post(
        "/auth/login",
        data={"identifier": "demo", "password": "demo123", "csrf_token": "invalid-token"},
    )
    assert res.status_code == 400


def test_post_with_valid_token_succeeds(client):
    page = client.get("/auth/login")
    assert page.status_code == 200
    match = TOKEN_INPUT_RE.search(page.get_data(as_text=True))
    assert match, "login form did not render a csrf_token input"
    token = match.group(1)

    res = client.post(
        "/auth/login",
        data={"identifier": "demo", "password": "demo123", "csrf_token": token},
        follow_redirects=False,
    )
    assert res.status_code == 302
