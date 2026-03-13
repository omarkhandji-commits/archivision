from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from time import monotonic

from fastapi import Header, HTTPException, Request, status

from app.core.config import settings


@dataclass(frozen=True)
class RateLimitPolicy:
    max_requests: int
    window_seconds: int
    label: str


_request_store: dict[str, deque[float]] = defaultdict(deque)


def require_internal_api_key(
    x_archivision_key: str | None = Header(default=None),
) -> None:
    if not settings.internal_api_key:
        return
    if x_archivision_key != settings.internal_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API interne invalide ou manquante.",
        )


def enforce_rate_limit(request: Request, policy: RateLimitPolicy) -> None:
    client_host = request.client.host if request.client else "unknown"
    key = f"{policy.label}:{client_host}"
    now = monotonic()
    bucket = _request_store[key]

    while bucket and now - bucket[0] > policy.window_seconds:
        bucket.popleft()

    if len(bucket) >= policy.max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Trop de requêtes sur {policy.label}. "
                "Merci de patienter avant de réessayer."
            ),
        )

    bucket.append(now)


def enforce_generation_rate_limit(request: Request) -> None:
    enforce_rate_limit(
        request,
        RateLimitPolicy(
            max_requests=settings.generation_rate_limit,
            window_seconds=settings.rate_limit_window_seconds,
            label="generation",
        ),
    )


def enforce_upload_rate_limit(request: Request) -> None:
    enforce_rate_limit(
        request,
        RateLimitPolicy(
            max_requests=settings.upload_rate_limit,
            window_seconds=settings.rate_limit_window_seconds,
            label="upload",
        ),
    )
