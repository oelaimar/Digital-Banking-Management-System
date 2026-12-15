from sqlalchemy import select
from sqlalchemy.orm import session

from app.users.models import Role, RoleName, User

class UserRepository:
    def __init__(self, db: session):
        self.db = db
        
    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))
    
    def get_role_by_name(self, name: RoleName):
        return self.db.scalar(select(Role).where(Role.name == name))
    
    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user
    
    def save(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user