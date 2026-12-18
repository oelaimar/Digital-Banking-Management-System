from typing import Annotated

from fastapi import APIRouter, Depends

from app.audit.dependencies import get_audit_service
from app.audit.schemas import AuditLogRead
from app.audit.service import AuditService
from app.core.pagination import Page, PaginationParams
from app.users.dependencies import require_roles
from app.users.models import RoleName

router = APIRouter(
    prefix="/audit-logs",
    tags=["audit"],
    dependencies=[Depends(require_roles(RoleName.ADMIN))],
)


@router.get("", response_model=Page[AuditLogRead])
def list_audit_logs(
    params: Annotated[PaginationParams, Depends()],
    service: Annotated[AuditService, Depends(get_audit_service)],
):
    items, total = service.list_logs(params)
    return Page.create(items, total, params)