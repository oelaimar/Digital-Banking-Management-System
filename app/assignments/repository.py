from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assignments.models import Assignment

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