from app.core.database import SessionLocal
from app.users.models import RoleName, User
from app.users.repository import UserRepository

def main() -> None:
    with SessionLocal() as db:
        repository = UserRepository(db)
        email = "adimn@email.com"
        if repository.get_by_email(email):
            print("Admin already exists")
            return
        
        role = repository.get_role_by_name(RoleName.ADMIN)
        admin = repository.add(User(first_name="System", last_name="Admin", email=email, role=role))
        db.commit()
        print(f"Admin created with id {admin.id}")
        
if __name__ == "__main__":
    main()