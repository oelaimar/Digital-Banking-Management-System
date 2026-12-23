import getpass
import os
import sys

from sqlalchemy import select

from app.assignments.models import Assignment
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.users.models import Role, RoleName, User

# first name, last name, email, role
DEMO_USERS = [
    ("Admin", "Root", "admin@email.com", RoleName.ADMIN),
    ("Karim", "Manager", "karim@email.com", RoleName.MANAGER),
    ("Nadia", "Manager", "nadia@email.com", RoleName.MANAGER),
    ("Sara", "Client", "sara@email.com", RoleName.CLIENT),
    ("Omar", "Client", "omar@email.com", RoleName.CLIENT),
]

# (client email, manager email)
DEMO_ASSIGNMENTS = [("sara@email.com", "karim@email.com")]


def read_password() -> str:
    password = os.getenv("DEMO_PASSWORD") or getpass.getpass("Demo password: ")
    if not 8 <= len(password) <= 64:
        sys.exit("Password must be between 8 and 64 characters")
    return password


def ensure_roles(db) -> dict[RoleName, Role]:
    roles = {}
    for name in RoleName:
        role = db.scalar(select(Role).where(Role.name == name))
        if role is None:
            role = Role(name=name)
            db.add(role)
            db.flush()
        roles[name] = role
    return roles


def ensure_users(db, roles: dict[RoleName, Role], password: str) -> dict[str, User]:
    password_hash = hash_password(password)
    users = {}
    for first_name, last_name, email, role_name in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                first_name=first_name,
                last_name=last_name,
                email=email,
                password_hash=password_hash,
                role=roles[role_name],
            )
            db.add(user)
            db.flush()
            print(f"created {email} ({role_name.value})")
        else:
            print(f"exists  {email}")
        users[email] = user
    return users


def ensure_assignments(db, users: dict[str, User]) -> None:
    for client_email, manager_email in DEMO_ASSIGNMENTS:
        client = users[client_email]
        existing = db.scalar(select(Assignment).where(Assignment.client_id == client.id))
        if existing is None:
            db.add(Assignment(client_id=client.id, manager_id=users[manager_email].id))
            print(f"assigned {client_email} -> {manager_email}")


def main() -> None:
    password = read_password()
    with SessionLocal() as db:
        roles = ensure_roles(db)
        users = ensure_users(db, roles, password)
        ensure_assignments(db, users)
        db.commit()
    print("Demo data ready")


if __name__ == "__main__":
    main()