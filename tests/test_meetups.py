# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
from datetime import datetime

import pytest

from app import create_app
from app.db import get_db

# test_data.sql: user 1 (test@test.com) owns Buddy (1), Bella (3), Lucy (5);
# user 2 (other@other.com) owns Max (2) and Charlie (4).
MAX = 2
BUDDY = 1
REQUEST = {"my_dog_id": str(BUDDY), "park": "Burns Park", "date": "2099-06-01", "time": "10:30"}


def meetups(app):
    with app.app_context():
        return [dict(r) for r in get_db().execute("SELECT * FROM meetups").fetchall()]


def send_request(client, auth):
    auth.login()
    return client.post(f"/meetups/new/{MAX}", data=REQUEST)


@pytest.mark.parametrize("path", ["/meetups/", f"/meetups/new/{MAX}"])
def test_logged_out_user_is_sent_to_login(client, path):
    assert client.get(path).headers["Location"] == "/auth/login"


def test_request_reaches_the_other_owner(client, auth, app):
    # Acceptance criterion 1: choose a park, date and time; the other owner receives it
    response = send_request(client, auth)
    assert response.headers["Location"] == "/meetups/"
    (row,) = meetups(app)
    assert (row["requester_id"], row["recipient_id"], row["status"]) == (1, 2, "pending")
    assert (row["park"], row["meet_at"]) == ("Burns Park", "2099-06-01 10:30")
    auth.logout()
    auth.login("other@other.com", "other")
    page = client.get("/meetups/").data.decode()
    assert "Buddy wants to meet Max" in page
    assert "Accept" in page and "Decline" in page


@pytest.mark.parametrize(("action", "requester_sees"), [("accept", "Upcoming"), ("decline", "Declined")])
def test_requester_sees_the_response(client, auth, app, action, requester_sees):
    # Acceptance criterion 2: accept or decline, and the requester is shown the response
    send_request(client, auth)
    auth.logout()
    auth.login("other@other.com", "other")
    client.post(f"/meetups/{meetups(app)[0]['id']}/{action}")
    auth.logout()
    auth.login()
    page = client.get("/meetups/").data.decode()
    assert requester_sees in page
    assert meetups(app)[0]["status"] == ("accepted" if action == "accept" else "declined")


def test_accepted_meetup_lists_park_time_and_both_dogs(client, auth, app):
    # Acceptance criterion 3: either owner sees park, date, time and both dogs
    send_request(client, auth)
    auth.logout()
    auth.login("other@other.com", "other")
    client.post(f"/meetups/{meetups(app)[0]['id']}/accept")
    when = datetime(2099, 6, 1, 10, 30).strftime("%a, %b") + " 1 at 10:30 AM"
    for email, password in [("other@other.com", "other"), ("test@test.com", "test")]:
        auth.logout()
        auth.login(email, password)
        upcoming = client.get("/meetups/").data.decode().split("<h2>Upcoming</h2>")[1].split("<h2>")[0]
        assert "Buddy &amp; Max" in upcoming
        assert "Burns Park" in upcoming and when in upcoming


def test_only_the_recipient_can_answer_and_only_once(client, auth, app):
    send_request(client, auth)
    meetup_id = meetups(app)[0]["id"]
    assert client.post(f"/meetups/{meetup_id}/accept").status_code == 404  # the requester
    auth.logout()
    auth.login("other@other.com", "other")
    client.post(f"/meetups/{meetup_id}/decline")
    assert client.post(f"/meetups/{meetup_id}/accept").status_code == 404  # already answered
    assert meetups(app)[0]["status"] == "declined"


@pytest.mark.parametrize(("change", "message"), [
    ({"park": ""}, b"Park is required."),
    ({"date": ""}, b"Date and time are required."),
    ({"time": "25:99"}, b"Date and time are required."),
    ({"date": "2001-01-01"}, b"Pick a date and time in the future."),
    ({"my_dog_id": str(MAX)}, b"Choose which of your dogs is going."),  # not the requester's dog
])
def test_invalid_request_is_rejected(client, auth, app, change, message):
    auth.login()
    response = client.post(f"/meetups/new/{MAX}", data={**REQUEST, **change})
    assert message in response.data
    assert meetups(app) == []


def test_cannot_request_a_meetup_with_your_own_dog(client, auth):
    auth.login()
    assert client.get(f"/meetups/new/{BUDDY}").status_code == 404


def test_blocking_stops_meetup_requests_both_ways(client, auth):
    auth.login()
    client.post("/matches/block/2")
    assert client.get(f"/meetups/new/{MAX}").status_code == 404
    auth.logout()
    auth.login("other@other.com", "other")
    assert client.get(f"/meetups/new/{BUDDY}").status_code == 404


def test_user_without_a_dog_is_sent_to_add_one(client, auth, app):
    with app.app_context():
        get_db().execute("DELETE FROM dogs WHERE owner_id = 1")
        get_db().commit()
    auth.login()
    assert client.get(f"/meetups/new/{MAX}").headers["Location"] == "/dogs/new"


def test_match_cards_link_to_a_meetup_request(client, auth):
    auth.login()
    assert f'href="/meetups/new/{MAX}"' in client.get("/matches/").data.decode()


def test_ensure_db_adds_the_meetups_table_to_an_existing_database(app, runner):
    # A database created before meetups existed keeps its data and gains the table
    with app.app_context():
        get_db().execute("DROP TABLE meetups")
        get_db().commit()
    runner.invoke(args=["ensure-db"])
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT name FROM sqlite_master WHERE name = 'meetups'").fetchone()
        assert db.execute("SELECT COUNT(*) FROM dogs").fetchone()[0] == 5


def test_demo_sandbox_starts_with_a_request_from_bella(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "main.sqlite"),
                      "PAWLINK_SANDBOX": True, "SANDBOX_DIR": str(tmp_path / "sandboxes")})
    page = app.test_client().get("/meetups/").data.decode()
    waiting = page.split("<h2>Waiting for you</h2>")[1].split("<h2>")[0]
    assert "Bella wants to meet Scout" in waiting
    assert "Burns Park, North Little Rock" in waiting
    assert "at 10:00 AM" in waiting
