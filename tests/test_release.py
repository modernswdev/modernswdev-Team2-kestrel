# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
import sqlite3

from app import create_app
from app.compatibility import calculate_miles, lookup_coordinates, score
from app.db import get_db
from app.demo import DEMO_DOGS


def test_healthz_answers_without_login(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_secret_key_and_database_come_from_environment(monkeypatch, tmp_path):
    db_path = str(tmp_path / "from-env.sqlite")
    monkeypatch.setenv("FLASK_SECRET_KEY", "not-the-dev-key")
    monkeypatch.setenv("FLASK_DATABASE", db_path)
    app = create_app()
    assert app.config["SECRET_KEY"] == "not-the-dev-key"
    assert app.config["DATABASE"] == db_path


def test_ensure_db_creates_tables_on_an_empty_database(tmp_path):
    db_path = tmp_path / "fresh.sqlite"
    app = create_app({"TESTING": True, "DATABASE": str(db_path)})
    result = app.test_cli_runner().invoke(args=["ensure-db"])
    assert "Initialized the database." in result.output
    tables = {row[0] for row in sqlite3.connect(db_path).execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"users", "dogs", "blocks"} <= tables


def test_ensure_db_leaves_existing_data_alone(app, runner):
    # A container restart runs ensure-db again; init-db would have wiped these rows
    result = runner.invoke(args=["ensure-db"])
    assert "left it as is" in result.output
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2
        assert get_db().execute("SELECT COUNT(*) FROM dogs").fetchone()[0] == 5


def test_seed_demo_adds_the_demo_dogs_once(app, runner):
    assert "Added 3 demo dog(s)." in runner.invoke(args=["seed-demo"]).output
    assert "Added 0 demo dog(s)." in runner.invoke(args=["seed-demo"]).output
    with app.app_context():
        names = {row["name"] for row in get_db().execute(
            "SELECT d.name FROM dogs d JOIN users u ON u.id = d.owner_id"
            " WHERE u.email LIKE '%@pawlink.demo'")}
    assert names == {"Bella", "Buddy", "Tank"}


def test_demo_dogs_score_as_the_presentation_says():
    # Slide 6: a new medium / athletic / outgoing dog in Bryant (72022)
    new_dog = {"zip_code": "72022", "size": 3, "energy_level": 4, "temperament": 4}
    expected = {"Bella": 24.0, "Buddy": 22.5, "Tank": 4.0}
    for _, name, _, _, zip_code, size, energy, temperament in DEMO_DOGS:
        miles = calculate_miles(lookup_coordinates(new_dog["zip_code"]), lookup_coordinates(zip_code))
        other = {"size": size, "energy_level": energy, "temperament": temperament}
        assert score(new_dog, other, miles) == expected[name], name
