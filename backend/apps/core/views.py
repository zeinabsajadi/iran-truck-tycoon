from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.services import database_is_reachable


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        healthy = database_is_reachable()
        state = "ok" if healthy else "unavailable"
        return Response(
            {"status": state, "database": state},
            status=200 if healthy else 503,
            headers={"Cache-Control": "no-store"},
        )
