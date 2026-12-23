import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789abcdef"
os.environ["LLM_API_KEY"] = ""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.accounts import models as _accounts_models
from app.audit import models as _transactions_models
from app.assignments.models import Assignment
from app.auth.token_service import TokenService
from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.users.models import Role, RoleName, User, UserStatus

PASSWORD = "Password123!"
# bcrypt is slow on purpose: hash once for the whole test session.
_PASSWORD_HASH = hash_password(PASSWORD)

USERS = [  # id, first_name, last_name, email, role
    (1, "Karim", "Manager", "karim@email.com", RoleName.MANAGER),
    (2, "Nadia", "Manager", "nadia@email.com", RoleName.MANAGER),
    (3, "Sara", "Client", "sara@email.com", RoleName.CLIENT),
    (4, "Admin", "Root", "admin@email.com", RoleName.ADMIN),
    (5, "Omar", "Client", "omar@email.com", RoleName.CLIENT),
]

_BY_EMAIL = {email: (uid, role) for uid, _, _, email, role in USERS}

@pytest.fixture
def engine():
    # StaticPool + check_same_thread=False: one shared in-memory database
    # across the threads used by TestClient.
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()
    
@pytest.fixture
def session_factory(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)

@pytest.fixture
def seeded(session_factory):
    """Roles, 5 users (Sara is a client of manager Karim; Nadia has no clients)."""
    with session_factory() as s:
        roles = {name: Role(name=name) for name in RoleName}
        s.add_all(roles.values())
        s.flush()
        for uid, first, last, email, role in USERS:
            s.add(User(id=uid, first_name=first, last_name=last, email=email,
                       password_hash=_PASSWORD_HASH, role=roles[role]))
        s.flush()
        s.add(Assignment(client_id=3, manager_id=1))
        s.commit()

@pytest.fixture
def client(session_factory, seeded):
    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth():
    """auth('sara@email.com') -> {'Authorization': 'Bearer <valid access token>'}"""
    tokens = TokenService(get_settings())

    def headers(email: str) -> dict[str, str]:
        user_id, role = _BY_EMAIL[email]
        return {"Authorization": f"Bearer {tokens.create_access_token(user_id, role.value)}"}

    return headers


@pytest.fixture
def make_token():
    """Builds tokens by hand, to test expired / wrong secret / unknown user."""
    settings = get_settings()

    def build(token_type="access", user_id=3, expires_in=timedelta(minutes=5), secret=None):
        now = datetime.now(UTC)
        payload = {"sub": str(user_id), "type": token_type, "role": "CLIENT",
                   "iat": now, "exp": now + expires_in}
        return jwt.encode(payload, secret or settings.jwt_secret_key,
                          algorithm=settings.jwt_algorithm)

    return build


@pytest.fixture
def set_user_status(session_factory):
    def change(email: str, status: UserStatus) -> None:
        with session_factory() as s:
            user = s.query(User).filter_by(email=email).one()
            user.status = status
            s.commit()

    return change
