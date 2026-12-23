import pytest
from sqlalchemy import select

from app.assignments.models import Assignment
from app.scripts import seed_demo
from app.users.models import Role, User

PASSWORD = "Password123!"


@pytest.fixture
def use_test_db(session_factory, monkeypatch):
    monkeypatch.setattr(seed_demo, "SessionLocal", session_factory)
    monkeypatch.setenv("DEMO_PASSWORD", PASSWORD)
    return session_factory


def counts(session_factory):
    with session_factory() as db:
        return (
            len(db.scalars(select(Role)).all()),
            len(db.scalars(select(User)).all()),
            len(db.scalars(select(Assignment)).all()),
        )


def test_seed_creates_roles_users_and_the_assignment(use_test_db):
    seed_demo.main()

    assert counts(use_test_db) == (3, 5, 1)
    with use_test_db() as db:
        sara = db.scalar(select(User).where(User.email == "sara@email.com"))
        assert sara.password_hash != PASSWORD
        assert sara.password_hash.startswith("$2")


def test_seed_is_idempotent(use_test_db):
    seed_demo.main()
    seed_demo.main()

    assert counts(use_test_db) == (3, 5, 1)


def test_seed_rejects_a_short_password(use_test_db, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "short")

    with pytest.raises(SystemExit):
        seed_demo.main()

    assert counts(use_test_db) == (0, 0, 0)


def test_seed_asks_for_the_password_when_the_variable_is_missing(use_test_db, monkeypatch):
    monkeypatch.delenv("DEMO_PASSWORD")
    monkeypatch.setattr(seed_demo.getpass, "getpass", lambda prompt: PASSWORD)

    seed_demo.main()

    assert counts(use_test_db) == (3, 5, 1)
