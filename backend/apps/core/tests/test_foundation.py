import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.db import connection
from django.test import RequestFactory
from rest_framework.response import Response
from rest_framework.views import APIView


@pytest.mark.django_db
def test_tests_run_on_supported_postgresql():
    assert connection.vendor == "postgresql"
    assert connection.pg_version >= 160000


def test_views_are_closed_by_default():
    class UnmarkedView(APIView):
        def get(self, request):
            return Response({"leaked": True})

    response = UnmarkedView.as_view()(RequestFactory().get("/"))

    assert response.status_code == 403


def load_settings(**overrides):
    env = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")} | overrides
    return subprocess.run(
        [sys.executable, "-c", "import config.settings as s; print(s.DEBUG)"],
        cwd=settings.BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_missing_secret_key_stops_startup():
    result = load_settings()

    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY is required" in result.stderr


def test_debug_is_off_unless_requested():
    result = load_settings(DJANGO_SECRET_KEY="x")

    assert result.stdout.strip() == "False", result.stderr


def test_invalid_boolean_is_rejected():
    result = load_settings(DJANGO_SECRET_KEY="x", DJANGO_DEBUG="maybe")

    assert result.returncode != 0
    assert "must be true or false" in result.stderr
