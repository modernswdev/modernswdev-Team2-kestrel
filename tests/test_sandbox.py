# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
import glob
import os
import time

import pytest

from app import create_app
from app.sandbox import COOKIE


@pytest.fixture
def sandbox_app(tmp_path):
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "unused.sqlite"),
        "PAWLINK_SANDBOX": True,
        "SANDBOX_DIR": str(tmp_path / "sandboxes"),
    })


def sandbox_files(app):
    return [p for p in glob.glob(os.path.join(app.config["SANDBOX_DIR"], "*.sqlite"))
            if not os.path.basename(p).startswith("template-")]


def test_new_visitor_starts_logged_in_with_ranked_matches(sandbox_app):
    page = sandbox_app.test_client().get("/matches/").data.decode()
    assert "Demo sandbox." in page
    assert "Log Out" in page
    # Scout (Bryant) is the visitor's dog: Bella 24.0, then Buddy 22.5, then Tank 4.0
    assert page.index("Bella") < page.index("Buddy") < page.index("Tank")


def test_sandbox_cookie_lasts_the_sandbox_lifetime(sandbox_app):
    response = sandbox_app.test_client().get("/")
    cookie = next(c for c in response.headers.getlist("Set-Cookie") if c.startswith(COOKIE + "="))
    assert "Max-Age=86400" in cookie
    assert "HttpOnly" in cookie


def test_visitors_cannot_see_each_others_changes(sandbox_app):
    alice, bob = sandbox_app.test_client(), sandbox_app.test_client()
    alice.post("/dogs/new", data={
        "name": "Pickles", "age": "1", "sex": "Female", "zip_code": "72204",
        "size": "2", "energy_level": "3", "temperament": "3"})
    assert b"Pickles" in alice.get("/dogs/").data
    assert b"Pickles" not in bob.get("/dogs/").data
    assert len(sandbox_files(sandbox_app)) == 2


def test_logging_in_and_out_keeps_the_sandbox(sandbox_app):
    client = sandbox_app.test_client()
    client.post("/auth/register", data={"email": "me@example.com", "password": "password123"})
    client.get("/auth/logout")
    client.post("/auth/login", data={"email": "me@example.com", "password": "password123"})
    assert b"<span>me</span>" in client.get("/").data
    assert len(sandbox_files(sandbox_app)) == 1


def test_start_over_gives_a_fresh_sandbox(sandbox_app):
    client = sandbox_app.test_client()
    client.post("/dogs/new", data={
        "name": "Pickles", "age": "1", "sex": "Female", "zip_code": "72204",
        "size": "2", "energy_level": "3", "temperament": "3"})
    first = sandbox_files(sandbox_app)
    client.post("/sandbox/reset")
    assert b"Pickles" not in client.get("/dogs/").data
    assert sandbox_files(sandbox_app) != first and len(sandbox_files(sandbox_app)) == 1


def test_sandboxes_idle_past_the_lifetime_are_deleted(sandbox_app):
    sandbox_app.test_client().get("/")
    (stale,) = sandbox_files(sandbox_app)
    old = time.time() - 25 * 3600
    os.utime(stale, (old, old))
    sandbox_app.test_client().get("/")  # a new visitor triggers the clean-up
    assert stale not in sandbox_files(sandbox_app)


def test_health_checks_and_bad_cookies_do_not_make_or_reach_sandboxes(sandbox_app):
    client = sandbox_app.test_client()
    client.get("/healthz")
    assert sandbox_files(sandbox_app) == []
    client.set_cookie(COOKIE, "../../etc/passwd")
    client.get("/")
    (path,) = sandbox_files(sandbox_app)
    assert os.path.dirname(path) == sandbox_app.config["SANDBOX_DIR"]


def test_sandbox_mode_is_off_by_default(tmp_path):
    # Its own folder, so a sandboxes/ left in the shared temp directory can't fail it
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "pawlink.sqlite")})
    page = app.test_client().get("/").data.decode()
    assert "Demo sandbox." not in page
    assert not (tmp_path / "sandboxes").exists()


def test_static_files_load_for_a_visitor_with_a_sandbox(sandbox_app):
    # Static requests carry the login cookie too; the user lookup must use the
    # visitor's sandbox, not the (here empty) main database
    client = sandbox_app.test_client()
    client.get("/")
    assert client.get("/static/manifest.json").status_code == 200
    assert client.get("/sw.js").status_code == 200
