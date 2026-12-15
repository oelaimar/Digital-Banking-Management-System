from app.assignments.models import Assignment
from app.assignments.schemas import AssignmentRead

def to_assignment_read(assignment: Assignment) -> AssignmentRead:
    return AssignmentRead(
        id=assignment.id,
        client_id=assignment.client_id,
        manager_id=assignment.manager_id,
        assigned_at=assignment.assigned_at,
    )
