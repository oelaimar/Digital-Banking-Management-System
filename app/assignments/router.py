from typing import Annotated
from fastapi import APIRouter, Depends, Query

from app.core.pagination import PaginationParams, Page
from app.auth.dependencies import get_current_user, require_roles
from app.users.dependencies import get_user_service
from app.users.models import RoleName, User
from app.users.schemas import UserRead
from app.assignments.dependencies import get_assignment_service
from app.assignments.schemas import AssignmentRead, ManagerAssign
from app.assignments.service import AssignmentService

router = APIRouter(prefix="/assignments", tags=["Assignments"], dependencies=[Depends(require_roles(RoleName.ADMIN))])

@router.put("/clients/{client_id}", response_model=AssignmentRead)
def assign_client(client_id: int, data: ManagerAssign, service: AssignmentService = Depends(get_assignment_service),) -> AssignmentRead:
    return service.assign(client_id, data.manager_id)

manager_router = APIRouter(
    prefix="/managers/me",
    tags=["managers"],
    dependencies=[Depends(require_roles(RoleName.MANAGER))],
)


@manager_router.get("/clients", response_model=Page[UserRead])
def list_my_clients(
    params: Annotated[PaginationParams, Depends()],
    current_user: User = Depends(get_current_user),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.list_clients(current_user.id, params)


@manager_router.get("/clients/{client_id}", response_model=UserRead)
def get_my_client(
    client_id: int,
    current_user: User = Depends(get_current_user),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.get_client(current_user.id, client_id)