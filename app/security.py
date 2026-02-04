from __future__ import annotations

import hmac
from typing import Optional

from fastapi import Depends, HTTPException, Security, status
from fastapi.security.api_key import APIKeyHeader

from app.config import settings


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def _is_valid_key(provided: str, allowed: list[str]) -> bool:
    # Constant-time compare across all keys (best-effort for Python).
    for k in allowed:
        if hmac.compare_digest(provided, k):
            return True
    return False


def require_api_key(api_key: Optional[str] = Security(api_key_header)) -> str:
    allowed = settings.parsed_api_keys()
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server API keys are not configured.",
        )

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if not _is_valid_key(api_key, allowed):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )
    return api_key


RequireAPIKey = Depends(require_api_key)

