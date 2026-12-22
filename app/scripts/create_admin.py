import getpass
import os
import sys

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.users.models import RoleName, User
from app.users.repository import UserRepository

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@email.com").lower()

def read_password() -> str:
    
    password = os.getenv("ADMIN_PASSWORD") or getpass.getpass("Admin Password: ")
    if not 8 <= len(password) <= 64:
        sys.exit("Password must be between 8 and 64 characters")
    return password

def main() -> None:
    with SessionLocal() as db:
        repository = UserRepository(db)
        if repository.get_by_email(ADMIN_EMAIL):
            print("Admin already exists")
            return
        
        password = read_password()
        role = repository.get_role_by_name(RoleName.ADMIN)
        admin = repository.add(
            User(
                first_name="System",
                last_name="Admin",
                email=ADMIN_EMAIL,
                password_hash=hash_password(password),
                role=role,
            )
        )
        db.commit()
        print(f"Admin created with id {admin.id}")
        
if __name__ == "__main__":
    main()