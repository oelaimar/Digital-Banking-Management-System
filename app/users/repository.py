from sqlalchemy import select, func, or_
from sqlalchemy.orm import session, contains_eager

from app.users.models import Role, RoleName, User, UserStatus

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
    
    def search(
        self,
        *,
        q: str | None,
        role: RoleName | None,
        status: UserStatus | None,
        sort_by: str,
        order: str,
        offset: int,
        limit: int,
    ) -> tuple[list[User], int]:
        condition = []
        if q:
            pattern = f"%{q}%"
            condition.append(
                or_(
                    User.first_name.ilike(pattern),
                    User.last_name.ilike(pattern),
                    User.email.ilike(pattern)
                )
            )
        if role:
            condition.append(Role.name == role)
        if status:
            condition.append(User.status == status)
        
        sortable = {
            "id" : User.id,
            "first_name" : User.first_name,
            "last_name" : User.last_name,
            "email" : User.email,
        }
        
        column = sortable[sort_by]
        direction = column.desc() if order == "desc" else column.asc()
        
        query = (
            select(User)
            .join(User.role)
            .options(contains_eager(User.role))
            .where(*condition)
            .order_by(direction, User.id)
            .offset(offset)
            .limit(limit)
        )
        count = (select(func.count(User.id)).select_from(User).join(User.role).where(*condition))
                
        users = list(self.db.scalars(query).all())
        total = self.db.scalar(count) or 0
        return users, total