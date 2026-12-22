from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.assignments.exceptions import AssignmentAlreadyExistsError
from app.assignments.repository import AssignmentRepository
from app.assignments.service_impl import AssignmentServiceImpl
from app.users.models import RoleName, UserStatus
from app.users.service import UserService


def test_assign_rolls_back_when_the_same_client_is_assigned_concurrently():
    # Two requests assign the same new client at the same time: both see
    # "no assignment yet", the unique constraint rejects the second save.
    db = Mock()
    repository = Mock(spec=AssignmentRepository)
    user_service = Mock(spec=UserService)
    user_service.get_user.side_effect = [
        Mock(role=RoleName.CLIENT, status=UserStatus.ACTIVE),
        Mock(role=RoleName.MANAGER, status=UserStatus.ACTIVE),
    ]
    repository.get_by_client.return_value = None
    repository.save.side_effect = IntegrityError("INSERT", {}, Exception("duplicate client"))
    service = AssignmentServiceImpl(db, repository, user_service)

    with pytest.raises(AssignmentAlreadyExistsError):
        service.assign(client_id=5, manager_id=2)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()
