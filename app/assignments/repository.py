from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.assignments.models import Assignment
from app.core.pagination import PaginationParams

class AssignmentRepository:
    def __init__(self, db: Session)-> None:
        self.db = db
        
    def get_by_client(self, client_id: int) -> Assignment | None:
        return self.db.scalar(
            select(Assignment).where(Assignment.client_id == client_id)
        )
    def save(self, assignment: Assignment) -> Assignment:
        self.db.add(assignment)
        self.db.flush()
        self.db.refresh(assignment)
        return assignment
    
    def is_assigned(self, manager_id: int, client_id: int) -> bool:
        stmt = select(Assignment.id).where(
            Assignment.manager_id == manager_id, Assignment.client_id == client_id
        )
        return self.db.scalar(stmt) is not None
    
    def list_client_ids(self, manager_id: int, params: PaginationParams) -> tuple[list[int], int]:
         base = select(Assignment.client_id).where(Assignment.manager_id == manager_id)
         total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
         stmt = base.order_by(Assignment.assigned_at.desc()).offset(params.offset).limit(params.size)
         return list(self.db.scalars(stmt).all()), total