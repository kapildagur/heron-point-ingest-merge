"""The status view for data-platform staff, as JSON and as a page."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ingest_merge.dependencies import MemberServiceDep
from ingest_merge.exception_handlers import error_responses
from ingest_merge.schemas.admin import StatusOut, status_out
from ingest_merge.security import AdminTenantDep, TenantDep

__all__ = ["router"]

router = APIRouter(tags=["admin"])
# Starlette's Jinja2 environment escapes every value, so no member field is trusted as markup.
templates = Jinja2Templates(directory=Path(__file__).resolve().parent.parent / "templates")


@router.get(
    "/v1/admin/status",
    summary="Ingest status of the tenant",
    operation_id="get_status",
    response_description="Counts, recent runs, flags, rejects and review candidates.",
    responses=error_responses(401, 503, 500, challenge="Bearer"),
)
async def status_json(tenant: TenantDep, service: MemberServiceDep) -> StatusOut:
    """Return counts, recent ingest runs, flagged rows and rejects for the tenant."""
    return status_out(await service.status(tenant))


@router.get(
    "/admin/status",
    response_class=HTMLResponse,
    summary="Ingest status page",
    operation_id="get_status_page",
    responses={
        200: {
            "description": "The status page.",
            "content": {"text/html": {"example": "<!doctype html><html lang='en'>...</html>"}},
        },
        **error_responses(401, 503, 500, challenge="Basic"),
    },
)
async def status_page(
    request: Request, tenant: AdminTenantDep, service: MemberServiceDep
) -> HTMLResponse:
    """Show the same report as a page. The browser asks for the tenant id and token."""
    report = await service.status(tenant)
    return templates.TemplateResponse(request, "status.html", {"tenant": tenant, "report": report})
