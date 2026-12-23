"""Bearer and basic authentication that maps a credential to one tenant."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBasic,
    HTTPBasicCredentials,
    HTTPBearer,
)

from ingest_merge.dependencies import SettingsDep

if TYPE_CHECKING:
    from pydantic import SecretStr

__all__ = ["AdminTenantDep", "TenantDep", "admin_tenant", "current_tenant"]

_bearer = HTTPBearer(
    auto_error=False, scheme_name="TenantToken", description="The token of one tenant."
)
_basic = HTTPBasic(
    auto_error=False, scheme_name="TenantBasic", description="Tenant id and token, for browsers."
)


def _tenant_for(tokens: dict[str, SecretStr], tenant: str | None, presented: str) -> str | None:
    """Compare against every token, so the time taken does not reveal which one matched."""
    found: str | None = None
    for name, token in tokens.items():
        matches = hmac.compare_digest(token.get_secret_value().encode(), presented.encode())
        if matches and (tenant is None or tenant == name):
            found = name
    return found


def _refuse(scheme: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid credential",
        headers={"WWW-Authenticate": scheme},
    )


async def current_tenant(
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    """Return the tenant of the bearer token, or raise `401`."""
    if credentials is None:
        raise _refuse("Bearer")
    tenant = _tenant_for(settings.tenant_tokens, None, credentials.credentials)
    if tenant is None:
        raise _refuse("Bearer")
    return tenant


async def admin_tenant(
    settings: SettingsDep,
    credentials: Annotated[HTTPBasicCredentials | None, Depends(_basic)],
) -> str:
    """Return the tenant for basic credentials (tenant id and token), or raise `401`."""
    if credentials is None:
        raise _refuse("Basic")
    tenant = _tenant_for(settings.tenant_tokens, credentials.username, credentials.password)
    if tenant is None:
        raise _refuse("Basic")
    return tenant


TenantDep = Annotated[str, Depends(current_tenant)]
AdminTenantDep = Annotated[str, Depends(admin_tenant)]
