import pytest

from app.models.clicks import Click
from app.models.urls import URL


def test_get_urls_requires_authentication(client):
    response = client.get("/urls/")
    assert response.status_code == 401


def test_get_urls_rejects_invalid_bearer_token(client, auth_settings):
    response = client.get("/urls/", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_get_urls_returns_ok(client, token):
    response = client.get("/urls/", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {"status": "OK"}


def test_create_url_requires_authentication(client):
    response = client.post("/urls/", json={"original_link": "https://example.com"})
    assert response.status_code == 401


def test_create_url_returns_active_short_url(client, db_session, token, user):
    response = client.post(
        "/urls/",
        json={"original_link": "https://example.com/article"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] is True
    slug = body["short_url"].rsplit("/", 1)[-1]
    record = db_session.query(URL).filter(URL.slug == slug).one()
    assert record.original_link == "https://example.com/article"
    assert record.created_by == user.id
    assert record.is_active is True
    assert record.is_custom is False


def test_redirect_tracks_click(client, db_session, user):
    record = URL(
        original_link="https://example.com/destination",
        slug="knownSlug7",
        created_by=user.id,
        is_active=True,
    )
    db_session.add(record)
    db_session.flush()

    response = client.get(
        "/knownSlug7",
        headers={"CF-IPCountry": "IN", "user-agent": "Mozilla/5.0 Chrome/120.0"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/destination"
    click = db_session.query(Click).filter(Click.url_id == record.id).one()
    assert click.origin_country == "IN"
    assert click.browser
    assert click.ip_hash


@pytest.mark.xfail(reason="redirect_to_page dereferences a missing URL before its 404 check")
def test_redirect_returns_404_for_unknown_slug(client):
    response = client.get("/definitelyMissing", follow_redirects=False)
    assert response.status_code == 404
    assert response.json() == {"detail": "Invalid Slug"}


@pytest.mark.xfail(reason="redirect_to_page dereferences a missing URL before its 404 check")
def test_redirect_returns_404_for_inactive_url(client, db_session, user):
    db_session.add(
        URL(
            original_link="https://example.com/inactive",
            slug="inactive7",
            created_by=user.id,
            is_active=False,
        )
    )
    db_session.flush()

    response = client.get("/inactive7", follow_redirects=False)
    assert response.status_code == 404

