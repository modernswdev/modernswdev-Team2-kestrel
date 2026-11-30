import pytest

def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"PawLink" in response.data


def test_home_page_links_manifest(client):
    response = client.get("/")
    assert b'rel="manifest"' in response.data


def test_manifest_is_valid_json(client):
    response = client.get("/static/manifest.json")
    assert response.status_code == 200
    assert response.get_json()["start_url"] == "/"


def test_service_worker_served_from_root(client):
    response = client.get("/sw.js")
    assert response.status_code == 200
    assert response.mimetype == "application/javascript"


def test_manifest_makes_the_app_installable(client):
    # Browsers need a name, a start URL, standalone display, and 192px and 512px icons
    manifest = client.get("/static/manifest.json").get_json()
    assert manifest["display"] == "standalone" and manifest["start_url"] == "/"
    sizes = {icon["sizes"] for icon in manifest["icons"]}
    assert {"192x192", "512x512"} <= sizes
    assert any(icon.get("purpose") == "maskable" for icon in manifest["icons"])


def test_every_manifest_icon_exists(client):
    for icon in client.get("/static/manifest.json").get_json()["icons"]:
        assert client.get(icon["src"]).status_code == 200, icon["src"]


def test_pages_link_the_app_icon_and_theme_color(client):
    page = client.get("/").data.decode()
    assert 'name="theme-color"' in page
    assert 'rel="apple-touch-icon"' in page
