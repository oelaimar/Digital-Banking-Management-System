from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password, verify_password
from app.main import app
from app.scripts import create_admin
from app.users.models import RoleName, User
from app.users.service_impl import UserServiceImpl


class TestErrorHandlers:
    def test_unknown_route_uses_the_standard_error_format(self, client):
        r = client.get("/does-not-exist")
        assert r.status_code == 404
        assert r.json()["code"] == "HTTP_ERROR"

    def test_wrong_method_uses_the_standard_error_format(self, client):
        r = client.delete("/auth/login")
        assert r.status_code == 405
        assert r.json()["code"] == "HTTP_ERROR"

    def test_unexpected_error_returns_500_without_leaking_details(self, client, auth):
        safe_client = TestClient(app, raise_server_exceptions=False)
        with patch.object(UserServiceImpl, "list_users",
                          side_effect=RuntimeError("secret internal detail")):
            r = safe_client.get("/users", headers=auth("admin@email.com"))
        assert r.status_code == 500
        assert r.json() == {"code": "INTERNAL_ERROR", "message": "An internal error occurred"}
        assert "secret" not in r.text


class TestSecurity:
    def test_hash_and_verify(self):
        hashed = hash_password("Password123!")
        assert hashed != "Password123!"
        assert verify_password("Password123!", hashed)
        assert not verify_password("another-password", hashed)

    def test_same_password_gives_different_hashes(self):
        assert hash_password("Password123!") != hash_password("Password123!")  # salted

    def test_a_malformed_stored_hash_is_a_failed_check_not_a_crash(self):
        assert verify_password("Password123!", "not-a-bcrypt-hash") is False


def test_access_token_of_a_deleted_user_is_rejected(client, make_token):
    token = make_token("access", user_id=999)
    r = client.get("/transactions/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
    assert r.json()["code"] == "INVALID_TOKEN"


class TestCreateAdminScript:
    @pytest.fixture
    def script(self, monkeypatch, session_factory, seeded):
        monkeypatch.setattr(create_admin, "SessionLocal", session_factory)
        monkeypatch.setattr(create_admin, "ADMIN_EMAIL", "root@email.com")

    def test_creates_an_admin_with_a_hashed_password(self, script, session_factory, monkeypatch, capsys):
        monkeypatch.setenv("ADMIN_PASSWORD", "Password123!")
        create_admin.main()
        with session_factory() as s:
            admin = s.query(User).filter_by(email="root@email.com").one()
            assert admin.role.name == RoleName.ADMIN
            assert admin.password_hash != "Password123!"
            assert verify_password("Password123!", admin.password_hash)
        assert "Admin created" in capsys.readouterr().out

    def test_running_it_twice_changes_nothing(self, script, session_factory, monkeypatch, capsys):
        monkeypatch.setattr(create_admin, "ADMIN_EMAIL", "admin@email.com")  # already seeded
        create_admin.main()
        assert "already exists" in capsys.readouterr().out
        with session_factory() as s:
            assert s.query(User).filter_by(email="admin@email.com").count() == 1

    def test_a_too_short_password_is_refused_and_nothing_is_created(
        self, script, session_factory, monkeypatch
    ):
        monkeypatch.setenv("ADMIN_PASSWORD", "short")
        with pytest.raises(SystemExit):
            create_admin.main()
        with session_factory() as s:
            assert s.query(User).filter_by(email="root@email.com").count() == 0
