from datetime import datetime

from pydantic import BaseModel

class ManagerAssign(BaseModel):
    manager_id: int
    
class AssignmentRead(BaseModel):
    id: int
    client_id: int
    manager_id: int
    assigned_at: datetime