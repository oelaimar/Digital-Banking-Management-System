from sqlalchemy import select, func, or_
from sqlalchemy.orm import session, contains_eager, joinedload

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
        return self.add(user)
    
    @staticmethod
    def _add_pattern(q: str):
        # Escape LIKE wildcards so the user's text is matched literally.
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        return or_(
            User.first_name.ilike(pattern, escape="\\"),
            User.last_name.ilike(pattern, escape="\\"),
            User.email.ilike(pattern, escape="\\"),
        )
    
    @staticmethod
    def _sort_direction(sort_by: str, order: str) -> str:
        sortable = {
            "id" : User.id,
            "first_name" : User.first_name,
            "last_name" : User.last_name,
            "email" : User.email,
        }
        column = sortable[sort_by]
        return column.desc() if order == "desc" else column.asc()
        
    @staticmethod
    def _build_query(conditions: list, direction: str, offset: int, limit: int):
        return (select(User)
                .join(User.role)
                .options(contains_eager(User.role))
                .where(*conditions)
                .order_by(direction, User.id)
                .offset(offset)
                .limit(limit))
    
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
        conditions = []
        if q:
            conditions.append(self._add_pattern(q))
        if role:
            conditions.append(Role.name == role)
        if status:
            conditions.append(User.status == status)
        
        direction = self._sort_direction(sort_by, order)
        
        query = self._build_query(conditions, direction, offset, limit)
        count = (select(func.count(User.id)).select_from(User).join(User.role).where(*conditions))
                
        users = list(self.db.scalars(query).all())
        total = self.db.scalar(count) or 0
        return users, total
    
    def get_by_ids(self, ids: list[int]) -> list[User]:
        if not ids:
            return []
        stmt = select(User).where(User.id.in_(ids)).options(joinedload(User.role))
        return list(self.db.scalars(stmt).all())  