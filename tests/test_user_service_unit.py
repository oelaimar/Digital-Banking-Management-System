from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.users.exceptions import EmailAlreadyExistsError, RoleNotFoundError
from app.users.models import Role, RoleName
from app.users.repository import UserRepository
from app.users.service_impl import UserServiceImpl


@pytest.fixture
def db():
    return Mock()


@pytest.fixture
def repository():
    return Mock(spec=UserRepository)


@pytest.fixture
def service(db, repository):
    return UserServiceImpl(db, repository)


@pytest.fixture
def data():
    payload = Mock()
    payload.first_name = "Ali"
    payload.last_name = "Test"
    payload.email = "Ali@Email.com"
    payload.password = "Password123!"
    payload.role = RoleName.CLIENT
    return payload


def test_create_user_fails_when_the_role_does_not_exist(service, repository, db, data):
    repository.get_by_email.return_value = None
    repository.get_role_by_name.return_value = None

    with pytest.raises(RoleNotFoundError):
        service.create_user(data)

    repository.add.assert_not_called()
    db.commit.assert_not_called()


def test_create_user_rolls_back_when_the_email_is_taken_concurrently(
    service, repository, db, data
):
    # Two sign-ups pass the email check at the same time: the database
    # unique constraint rejects the second one at commit.
    repository.get_by_email.return_value = None
    repository.get_role_by_name.return_value = Role(name=RoleName.CLIENT)
    db.commit.side_effect = IntegrityError("INSERT", {}, Exception("duplicate email"))

    with pytest.raises(EmailAlreadyExistsError):
        service.create_user(data)

    db.rollback.assert_called_once()
