from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from app.auth.exceptions import (
    ExpiredTokenError,
    InvalidCredentialsError,
    InvalidTokenError,
    UserBlockedError,
    WrongTokenTypeError,
)
from app.auth.schemas import LoginRequest, RefreshRequest
from app.auth.service_impl import AuthServiceImpl
from app.auth.token_service import TokenService, TokenType
from app.users.models import RoleName, UserStatus
from app.users.service import UserService


def make_user(status=UserStatus.ACTIVE, user_id=3, role=RoleName.CLIENT):
    return SimpleNamespace(
        id=user_id, password_hash="stored-hash", status=status,
        role=SimpleNamespace(name=role),
    )


@pytest.fixture
def user_service():
    return Mock(spec=UserService)


@pytest.fixture
def token_service():
    tokens = Mock(spec=TokenService)
    tokens.access_expires_in = 900
    tokens.create_access_token.return_value = "access-token"
    tokens.create_refresh_token.return_value = "refresh-token"
    return tokens


@pytest.fixture
def service(user_service, token_service):
    return AuthServiceImpl(user_service, token_service)


LOGIN = LoginRequest(email="sara@email.com", password="Password123!")


class TestLogin:
    @patch("app.auth.service_impl.verify_password", return_value=True)
    def test_success_issues_both_tokens(self, verify, service, user_service, token_service):
        user_service.find_by_email.return_value = make_user()

        result = service.login(LOGIN)

        assert result.access_token == "access-token"
        assert result.refresh_token == "refresh-token"
        assert result.expires_in == 900
        user_service.find_by_email.assert_called_once_with("sara@email.com")
        verify.assert_called_once_with("Password123!", "stored-hash")
        token_service.create_access_token.assert_called_once_with(3, "CLIENT")
        token_service.create_refresh_token.assert_called_once_with(3)

    @patch("app.auth.service_impl.verify_password")
    def test_unknown_email_is_rejected_without_checking_a_password(
        self, verify, service, user_service, token_service
    ):
        user_service.find_by_email.return_value = None

        with pytest.raises(InvalidCredentialsError):
            service.login(LOGIN)

        verify.assert_not_called()
        token_service.create_access_token.assert_not_called()

    @patch("app.auth.service_impl.verify_password", return_value=False)
    def test_wrong_password_is_rejected(self, verify, service, user_service, token_service):
        user_service.find_by_email.return_value = make_user()

        with pytest.raises(InvalidCredentialsError):
            service.login(LOGIN)

        token_service.create_access_token.assert_not_called()
        token_service.create_refresh_token.assert_not_called()

    @patch("app.auth.service_impl.verify_password", return_value=True)
    def test_blocked_user_is_rejected_after_password_check(
        self, verify, service, user_service, token_service
    ):
        user_service.find_by_email.return_value = make_user(UserStatus.BLOCKED)

        with pytest.raises(UserBlockedError):
            service.login(LOGIN)

        verify.assert_called_once()
        token_service.create_access_token.assert_not_called()

    @patch("app.auth.service_impl.verify_password", return_value=False)
    def test_blocked_user_with_wrong_password_does_not_leak_status(
        self, verify, service, user_service
    ):
        user_service.find_by_email.return_value = make_user(UserStatus.BLOCKED)

        with pytest.raises(InvalidCredentialsError):
            service.login(LOGIN)


class TestRefresh:
    DATA = RefreshRequest(refresh_token="some-refresh-token")

    def test_success_rotates_both_tokens(self, service, user_service, token_service):
        token_service.decode.return_value = {"sub": "3", "type": "refresh"}
        user_service.find_by_id.return_value = make_user()

        result = service.refresh(self.DATA)

        token_service.decode.assert_called_once_with("some-refresh-token", TokenType.REFRESH)
        user_service.find_by_id.assert_called_once_with(3)
        assert result.access_token == "access-token"
        assert result.refresh_token == "refresh-token"

    @pytest.mark.parametrize("error", [WrongTokenTypeError, ExpiredTokenError, InvalidTokenError])
    def test_token_errors_propagate_and_stop_the_flow(
        self, error, service, user_service, token_service
    ):
        token_service.decode.side_effect = error()

        with pytest.raises(error):
            service.refresh(self.DATA)

        user_service.find_by_id.assert_not_called()
        token_service.create_access_token.assert_not_called()

    def test_deleted_user_is_an_invalid_token(self, service, user_service, token_service):
        token_service.decode.return_value = {"sub": "999"}
        user_service.find_by_id.return_value = None

        with pytest.raises(InvalidTokenError):
            service.refresh(self.DATA)

        token_service.create_access_token.assert_not_called()

    def test_blocked_user_cannot_refresh(self, service, user_service, token_service):
        token_service.decode.return_value = {"sub": "3"}
        user_service.find_by_id.return_value = make_user(UserStatus.BLOCKED)

        with pytest.raises(UserBlockedError):
            service.refresh(self.DATA)

        token_service.create_refresh_token.assert_not_called()
