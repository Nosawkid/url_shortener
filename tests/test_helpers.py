import string

from app.helpers.urls import generate_random_slug


def test_generate_random_slug_uses_requested_length_and_charset():
    allowed = set(string.ascii_letters + string.digits)
    slug = generate_random_slug(24)
    assert len(slug) == 24
    assert set(slug) <= allowed


def test_generate_random_slug_default_length():
    assert len(generate_random_slug()) == 7
