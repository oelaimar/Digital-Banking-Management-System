from pydantic import BaseModel, EmailStr, Field
from typing import Literal

from app.users.models import RoleName, UserStatus

class  UserCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    role: RoleName
    
class UserUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    
class UserRead(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: EmailStr
    status: UserStatus
    role: RoleName
    
class UserFilters(BaseModel):
    q: str | None = None
    role: RoleName | None = None
    status: UserStatus | None = None
    sort_by: Literal["id", "first_name", "last_name", "email"] = "id"
    order: Literal["asc", "desc"] = "asc"    