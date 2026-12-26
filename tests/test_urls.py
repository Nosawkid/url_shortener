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
    assert response.json() == {"status": True, "slugs": []}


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



def test_redirect_returns_404_for_unknown_slug(client):
    response = client.get("/definitelyMissing", follow_redirects=False)
    assert response.status_code == 404
    assert response.json() == {"detail": "Invalid Slug"}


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


def test_repeat_redirects_reach_dashboard(client, token):
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/urls/", headers=headers,
                          json={"original_link": "https://example.org/article"})
    assert created.status_code == 200
    slug = created.json()["short_url"].rsplit("/", 1)[1]
    for _ in range(6):
        response = client.get(f"/{slug}", follow_redirects=False)
        assert response.status_code == 302
    for path in ("/urls/analytics", f"/urls/{slug}/analytics"):
        response = client.get(path, headers=headers)
        assert response.status_code == 200
        assert response.json()["total_clicks"] == 6


def test_qr_rate_limit(client, token):
    headers = {"Authorization": f"Bearer {token}"}
    for i in range(4):
        response = client.get("/urls/qr", headers=headers,
                              params={"url": "https://example.org/a"})
        if i < 3:
            assert response.status_code == 200
            assert response.content.startswith(b"\x89PNG")
        else:
            assert response.status_code == 429
