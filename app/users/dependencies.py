from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.users.repository import UserRepository
from app.users.service import UserService
from app.users.service_impl import UserServiceImpl

def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)

def get_user_service(db: Session = Depends(get_db), repository: UserRepository = Depends(get_user_repository)) -> UserService:
    return UserServiceImpl(db, repository)
