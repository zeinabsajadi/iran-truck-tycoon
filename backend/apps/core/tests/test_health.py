import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.db import OperationalError, connection

URL = "/api/v1/health"


@pytest.mark.django_db
def test_healthy_when_database_answers(client):
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    assert response.headers["Cache-Control"] == "no-store"


def test_unavailable_without_leaking_error_details(client, monkeypatch):
    def broken_cursor():
        raise OperationalError("password authentication failed for secret-user")

    monkeypatch.setattr(connection, "cursor", broken_cursor)

    response = client.get(URL)

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}
    assert b"secret-user" not in response.content


def test_real_connection_failure_returns_503():
    """A separate process pointed at a closed port, so nothing is mocked."""
    code = (
        "import django; django.setup();"
        "from django.test import Client;"
        "print(Client().get('/api/v1/health').status_code)"
    )
    env = os.environ | {
        "DJANGO_SETTINGS_MODULE": "config.test_settings",
        "POSTGRES_HOST": "127.0.0.1",
        "POSTGRES_PORT": "1",
    }

    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=settings.BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.stdout.strip() == "503", result.stderr


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_health_is_read_only(client, method):
    assert getattr(client, method)(URL).status_code == 405
