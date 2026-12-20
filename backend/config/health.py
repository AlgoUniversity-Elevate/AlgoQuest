import uuid

from django.core.cache import cache
from django.db import connections
from django.http import JsonResponse


def healthz(request):
    return JsonResponse({"status": "ok"})


def readyz(request):
    checks = {}

    # Ask the database to run a tiny query.
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception:  # noqa: BLE001 - database driver errors vary by backend.
        checks["database"] = "error"

    # Store and read a temporary value in Django's cache.
    try:
        key = f"readiness:{uuid.uuid4()}"
        cache.set(key, "ok", timeout=5)
        if cache.get(key) != "ok":
            raise RuntimeError("Cache check failed")
        cache.delete(key)
        checks["cache"] = "ok"
    except Exception:  # noqa: BLE001 - cache backend errors vary by backend.
        checks["cache"] = "error"

    # This project doesn't currently have a job queue configured.
    checks["queue"] = "not_configured"

    ready = checks["database"] == "ok" and checks["cache"] == "ok"
    return JsonResponse(
        {"status": "ok" if ready else "error", "checks": checks},
        status=200 if ready else 503,
    )
