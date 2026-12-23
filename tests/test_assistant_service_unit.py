from unittest.mock import Mock

import pytest

from app.assistant.exceptions import AssistantTimeoutError
from app.assistant.llm_client import LLMClient
from app.assistant.prompts import build_system_prompt
from app.assistant.schemas import AssistantRequest, AssistantResponse
from app.assistant.service_impl import AssistantServiceImpl
from app.transactions.limits import WITHDRAWAL_LIMITS
from app.users.models import RoleName


def make_service(answer="Fake answer"):
    client = Mock(spec=LLMClient)
    client.generate.return_value = answer
    return AssistantServiceImpl(client), client


def test_ask_returns_the_answer_of_the_client():
    service, client = make_service("Hello there")
    actor = Mock(role=RoleName.CLIENT)

    response = service.ask(actor, AssistantRequest(message="  What is a transfer? "))

    assert response == AssistantResponse(answer="Hello there")
    client.generate.assert_called_once()
    system_prompt, user_message = client.generate.call_args.args
    assert user_message == "What is a transfer?"
    assert "CLIENT" in system_prompt


def test_provider_failure_is_not_swallowed():
    service, client = make_service()
    client.generate.side_effect = AssistantTimeoutError()

    with pytest.raises(AssistantTimeoutError):
        service.ask(Mock(role=RoleName.ADMIN), AssistantRequest(message="hi"))


def test_prompt_contains_the_real_limits_of_every_account_type():
    prompt = build_system_prompt("CLIENT")

    for account_type, (per_operation, per_day) in WITHDRAWAL_LIMITS.items():
        assert account_type.value.lower() in prompt
        assert str(per_operation) in prompt
        assert str(per_day) in prompt


@pytest.mark.parametrize("role", ["CLIENT", "MANAGER", "ADMIN"])
def test_prompt_mentions_the_role_and_has_no_unfilled_placeholder(role):
    prompt = build_system_prompt(role)

    assert f"role on the platform is: {role}" in prompt
    assert "{" not in prompt and "}" not in prompt


def test_prompt_keeps_the_banking_scope_rule():
    assert "I can only help with banking questions." in build_system_prompt("CLIENT")