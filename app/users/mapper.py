from app.users.models import User
from app.users.schemas import UserRead

def to_user_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        status=user.status,
        role=user.role.name,        
    )
    
    