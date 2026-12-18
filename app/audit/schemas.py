from datetime import datetime

from pydantic import BaseModel, ConfigDict

class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    user_id: int
    action: str
    entity_type: str
    entity_id: int
    details: str | None
    created_at: datetime
    
    