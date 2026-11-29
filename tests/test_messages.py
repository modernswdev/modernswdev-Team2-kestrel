# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
import re

import pytest

from app import create_app
from app.db import get_db

# test_data.sql: user 1 (test@test.com) owns Buddy, Bella, Lucy; user 2 (other@other.com) owns Max, Charlie.
OTHER = 2


def message_rows(app):
    with app.app_context():
        return [dict(r) for r in get_db().execute("SELECT * FROM messages").fetchall()]


def send(client, text, to=OTHER):
    return client.post(f"/messages/{to}", data={"body": text})


@pytest.mark.parametrize("path", ["/messages/", f"/messages/{OTHER}"])
def test_logged_out_user_is_sent_to_login(client, path):
    assert client.get(path).headers["Location"] == "/auth/login"


def test_messages_are_visible_to_both_people(client, auth, app):
    # Acceptance criterion 1
    auth.login()
    assert send(client, "Does Saturday work for Buddy and Max?").headers["Location"] == f"/messages/{OTHER}"
    auth.logout()
    auth.login("other@other.com", "other")
    assert "Does Saturday work for Buddy and Max?" in client.get("/messages/1").data.decode()
    send(client, "Saturday is great!", to=1)
    auth.logout()
    auth.login()
    thread = client.get(f"/messages/{OTHER}").data.decode()
    assert thread.index("Does Saturday work") < thread.index("Saturday is great!")


def test_each_message_shows_when_it_was_sent(client, auth, app):
    # Acceptance criterion 2: a machine-readable UTC timestamp the page shows in local time
    auth.login()
    send(client, "Hello!")
    sent_at = message_rows(app)[0]["sent_at"]
    page = client.get(f"/messages/{OTHER}").data.decode()
    assert f'<time class="local-time" datetime="{sent_at.replace(" ", "T")}Z">' in page
    assert re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC", page)


@pytest.mark.parametrize("blank", ["", "   ", "\n\t "])
def test_blank_messages_are_not_sent(client, auth, app, blank):
    # Acceptance criterion 3, enforced by the server even if the page script is bypassed
    auth.login()
    response = send(client, blank)
    assert b"Message can&#39;t be blank." in response.data
    assert message_rows(app) == []


def test_send_button_is_tied_to_the_message_box(client, auth):
    # Acceptance criterion 3 in the page: static/js/pawlink.js disables this button while the box is empty
    auth.login()
    page = client.get(f"/messages/{OTHER}").data.decode()
    assert 'data-needs-text="body"' in page and 'id="body"' in page
    assert "/static/js/pawlink.js" in page


def test_overlong_message_is_rejected(client, auth, app):
    auth.login()
    assert b"at most 1000 characters" in send(client, "x" * 1001).data
    assert message_rows(app) == []


def test_messages_are_escaped(client, auth):
    auth.login()
    send(client, "<script>alert(1)</script>")
    page = client.get(f"/messages/{OTHER}").data.decode()
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page


def test_cannot_message_yourself_or_someone_unknown(client, auth):
    auth.login()
    assert client.get("/messages/1").status_code == 404
    assert client.get("/messages/999").status_code == 404


def test_blocking_stops_messages_both_ways(client, auth, app):
    auth.login()
    send(client, "hi")
    client.post("/matches/block/2")
    assert client.get(f"/messages/{OTHER}").status_code == 404
    assert "other" not in client.get("/messages/").data.decode().split("<main")[1]
    auth.logout()
    auth.login("other@other.com", "other")
    assert client.get("/messages/1").status_code == 404


def test_inbox_lists_each_conversation_once_with_the_latest_message(client, auth):
    auth.login()
    send(client, "first")
    send(client, "second")
    inbox = client.get("/messages/").data.decode()
    assert inbox.count('href="/messages/2"') == 1
    assert "You: second" in inbox and "first" not in inbox


def test_match_cards_link_to_messages(client, auth):
    auth.login()
    assert f'href="/messages/{OTHER}"' in client.get("/matches/").data.decode()


def test_demo_sandbox_starts_with_a_message_from_bella(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "main.sqlite"),
                      "PAWLINK_SANDBOX": True, "SANDBOX_DIR": str(tmp_path / "sandboxes")})
    client = app.test_client()
    inbox = client.get("/messages/").data.decode()
    assert "bella.owner" in inbox and "Bella would love to meet Scout" in inbox
