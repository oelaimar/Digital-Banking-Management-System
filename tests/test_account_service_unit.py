from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.accounts.exceptions import AccountAlreadyExistsError
from app.accounts.repository import AccountRepository
from app.accounts.service_impl import AccountServiceImpl
from app.assignments.service import AssignmentService
from app.audit.service import AuditService
from app.users.models import RoleName, UserStatus
from app.users.service import UserService


def test_create_account_rolls_back_when_the_same_account_is_created_concurrently():
    # Two requests open the same account type for the same client at the
    # same time: both pass the existence check, the unique constraint
    # rejects the second one at commit.
    db = Mock()
    repository = Mock(spec=AccountRepository)
    user_service = Mock(spec=UserService)
    user_service.get_user.return_value = Mock(
        id=3, role=RoleName.CLIENT, status=UserStatus.ACTIVE
    )
    repository.get_by_user_and_type.return_value = None
    repository.exists_by_number.return_value = False
    db.commit.side_effect = IntegrityError("INSERT", {}, Exception("duplicate account"))
    service = AccountServiceImpl(
        db, repository, user_service, Mock(spec=AssignmentService), Mock(spec=AuditService)
    )
    actor = Mock()
    actor.role.name = RoleName.ADMIN
    data = Mock(user_id=3, type=Mock(value="CURRENT"))

    with pytest.raises(AccountAlreadyExistsError):
        service.create_account(actor, data)

    db.rollback.assert_called_once()
