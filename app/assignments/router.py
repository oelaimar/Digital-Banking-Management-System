from fastapi import APIRouter, Depends

from app.assignments.dependencies import get_assignment_service
from app.assignments.schemas import AssignmentRead, ManagerAssign
from app.assignments.service import AssignmentService

router = APIRouter(prefix="/assignments", tags=["Assignments"])

@router.put("/clients/{client_id}", response_model=AssignmentRead)
def assign_client(client_id: int, data: ManagerAssign, service: AssignmentService = Depends(get_assignment_service),) -> AssignmentRead:
    return service.assign(client_id, data.manager_id)
