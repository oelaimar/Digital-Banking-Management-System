from datetime import timedelta

from app.core.config import get_settings
from app.users.models import UserStatus

PASSWORD = "Password123!"


def login(client, email="sara@email.com", password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


class TestLogin:
    def test_success_returns_both_tokens(self, client):
        r = login(client)
        body = r.json()
        assert r.status_code == 200
        assert body["token_type"] == "bearer"
        assert body["access_token"] and body["refresh_token"]
        assert body["expires_in"] == get_settings().access_token_expire_minutes * 60

    def test_email_is_case_insensitive(self, client):
        assert login(client, email="SARA@EMAIL.COM").status_code == 200

    def test_wrong_password(self, client):
        r = login(client, password="wrong-password")
        assert r.status_code == 401
        assert r.json()["code"] == "INVALID_CREDENTIALS"

    def test_unknown_email_gives_same_answer_as_wrong_password(self, client):
        wrong_pw = login(client, password="wrong-password")
        unknown = login(client, email="nobody@email.com")
        assert unknown.status_code == 401
        assert unknown.json() == wrong_pw.json()  # no user enumeration

    def test_missing_password_is_422(self, client):
        r = client.post("/auth/login", json={"email": "sara@email.com"})
        assert r.status_code == 422
        assert r.json()["code"] == "VALIDATION_ERROR"

    def test_blocked_user_cannot_login(self, client, set_user_status):
        set_user_status("sara@email.com", UserStatus.BLOCKED)
        r = login(client)
        assert r.status_code == 403
        assert r.json()["code"] == "USER_BLOCKED"


class TestRefresh:
    def refresh(self, client, token):
        return client.post("/auth/refresh", json={"refresh_token": token})

    def test_success_returns_new_pair(self, client):
        token = login(client).json()["refresh_token"]
        r = self.refresh(client, token)
        assert r.status_code == 200
        assert r.json()["access_token"] and r.json()["refresh_token"]

    def test_access_token_is_rejected(self, client):
        access = login(client).json()["access_token"]
        r = self.refresh(client, access)
        assert r.status_code == 401
        assert r.json()["code"] == "WRONG_TOKEN_TYPE"

    def test_tampered_token(self, client):
        token = login(client).json()["refresh_token"]
        r = self.refresh(client, token + "x")
        assert r.status_code == 401
        assert r.json()["code"] == "INVALID_TOKEN"

    def test_garbage_token(self, client):
        assert self.refresh(client, "garbage").status_code == 401

    def test_expired_token(self, client, make_token):
        old = make_token("refresh", expires_in=timedelta(seconds=-10))
        r = self.refresh(client, old)
        assert r.status_code == 401
        assert r.json()["code"] == "TOKEN_EXPIRED"

    def test_blocked_user_cannot_refresh(self, client, set_user_status):
        token = login(client).json()["refresh_token"]
        set_user_status("sara@email.com", UserStatus.BLOCKED)
        r = self.refresh(client, token)
        assert r.status_code == 403
        assert r.json()["code"] == "USER_BLOCKED"

    def test_deleted_user_token_is_invalid(self, client, make_token):
        r = self.refresh(client, make_token("refresh", user_id=999))
        assert r.status_code == 401


class TestProtectedRoutes:
    URL = "/transactions/me"

    def test_missing_token(self, client):
        r = client.get(self.URL)
        assert r.status_code == 401
        assert r.json()["code"] == "MISSING_TOKEN"
        assert r.headers["www-authenticate"] == "Bearer"

    def test_old_x_user_id_header_is_ignored(self, client):
        assert client.get(self.URL, headers={"X-User-Id": "3"}).status_code == 401

    def test_garbage_token(self, client):
        r = client.get(self.URL, headers={"Authorization": "Bearer garbage"})
        assert r.status_code == 401
        assert r.json()["code"] == "INVALID_TOKEN"

    def test_refresh_token_cannot_be_used_as_access(self, client):
        refresh = login(client).json()["refresh_token"]
        r = client.get(self.URL, headers={"Authorization": f"Bearer {refresh}"})
        assert r.status_code == 401
        assert r.json()["code"] == "WRONG_TOKEN_TYPE"

    def test_expired_access_token(self, client, make_token):
        old = make_token("access", expires_in=timedelta(seconds=-10))
        r = client.get(self.URL, headers={"Authorization": f"Bearer {old}"})
        assert r.status_code == 401
        assert r.json()["code"] == "TOKEN_EXPIRED"

    def test_token_signed_with_another_secret(self, client, make_token):
        forged = make_token("access", secret="another-secret-0123456789abcdef-0123456789")
        r = client.get(self.URL, headers={"Authorization": f"Bearer {forged}"})
        assert r.status_code == 401
        assert r.json()["code"] == "INVALID_TOKEN"

    def test_valid_token(self, client, auth):
        assert client.get(self.URL, headers=auth("sara@email.com")).status_code == 200

    def test_blocked_user_with_still_valid_token(self, client, auth, set_user_status):
        headers = auth("sara@email.com")
        set_user_status("sara@email.com", UserStatus.BLOCKED)
        r = client.get(self.URL, headers=headers)
        assert r.status_code == 403
        assert r.json()["code"] == "USER_BLOCKED"
