"""CSRF protection tests (NFR-02, issue #15).

Verifies that state-changing requests without a valid CSRF token are rejected with 400,
and that HTML forms include the hidden csrf_token input.
"""

import re

import pytest

from app import create_app


@pytest.fixture
def app():
    application = create_app()
    application.config["CSRF_ENABLED"] = True
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def test_post_without_csrf_token_is_rejected(client):
    res = client.post("/auth/login", data={"identifier": "demo", "password": "demo123"})
    assert res.status_code == 400
    assert b"CSRF" in res.data


def test_post_with_wrong_csrf_token_is_rejected(client):
    with client.session_transaction() as sess:
        sess["csrf_token"] = "expected-token"
    res = client.post(
        "/auth/login",
        data={"identifier": "demo", "password": "demo123", "csrf_token": "wrong-token"},
    )
    assert res.status_code == 400
    assert b"CSRF" in res.data


def test_login_form_embeds_csrf_token_matching_session(client):
    page = client.get("/auth/login")
    assert page.status_code == 200
    match = re.search(rb'name="csrf_token"\s+value="([0-9a-f]+)"', page.data)
    assert match is not None
    with client.session_transaction() as sess:
        assert sess.get("csrf_token") == match.group(1).decode("ascii")
