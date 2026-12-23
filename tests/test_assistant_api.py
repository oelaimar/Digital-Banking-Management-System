import pytest

from app.assistant.dependencies import get_llm_client
from app.assistant.exceptions import (
    AssistantNotConfiguredError,
    AssistantProviderAuthError,
    AssistantRateLimitError,
    AssistantTimeoutError,
    AssistantUnavailableError,
)
from app.assistant.llm_client import LLMClient
from app.main import app
from app.users.models import UserStatus

URL = "/assistant/chat"


class FakeLLM(LLMClient):
    def __init__(self):
        self.calls = []
        self.error = None
        self.answer = "Fake answer"

    def generate(self, system_prompt, user_message):
        self.calls.append((system_prompt, user_message))
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def fake_llm(client):
    fake = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    return fake


@pytest.mark.parametrize(
    "email, role",
    [
        ("sara@email.com", "CLIENT"),
        ("karim@email.com", "MANAGER"),
        ("admin@email.com", "ADMIN"),
    ],
)
def test_every_role_can_use_the_assistant(client, fake_llm, auth, email, role):
    response = client.post(URL, json={"message": "What is a transfer?"}, headers=auth(email))

    assert response.status_code == 200
    assert response.json() == {"answer": "Fake answer"}
    system_prompt, user_message = fake_llm.calls[0]
    assert user_message == "What is a transfer?"
    assert f"role on the platform is: {role}" in system_prompt


def test_assistant_requires_a_token(client, fake_llm):
    response = client.post(URL, json={"message": "hello"})

    assert response.status_code == 401
    assert response.json()["code"] == "MISSING_TOKEN"
    assert fake_llm.calls == []


def test_blocked_user_cannot_use_the_assistant(client, fake_llm, auth, set_user_status):
    headers = auth("sara@email.com")
    set_user_status("sara@email.com", UserStatus.BLOCKED)

    response = client.post(URL, json={"message": "hello"}, headers=headers)

    assert response.status_code == 403
    assert response.json()["code"] == "USER_BLOCKED"
    assert fake_llm.calls == []


@pytest.mark.parametrize("message", ["", "   ", "x" * 1001])
def test_invalid_message_is_rejected_before_reaching_the_provider(
    client, fake_llm, auth, message
):
    response = client.post(URL, json={"message": message}, headers=auth("sara@email.com"))

    assert response.status_code == 422
    assert fake_llm.calls == []


def test_missing_message_field_is_rejected(client, fake_llm, auth):
    response = client.post(URL, json={}, headers=auth("sara@email.com"))

    assert response.status_code == 422


@pytest.mark.parametrize(
    "error, status, code",
    [
        (AssistantTimeoutError(), 504, "ASSISTANT_TIMEOUT"),
        (AssistantRateLimitError(), 503, "ASSISTANT_RATE_LIMITED"),
        (AssistantUnavailableError(), 502, "ASSISTANT_UNAVAILABLE"),
        (AssistantProviderAuthError(), 502, "ASSISTANT_PROVIDER_AUTH"),
        (AssistantNotConfiguredError(), 503, "ASSISTANT_NOT_CONFIGURED"),
    ],
)
def test_provider_failures_become_clean_http_errors(
    client, fake_llm, auth, error, status, code
):
    fake_llm.error = error

    response = client.post(URL, json={"message": "hello"}, headers=auth("sara@email.com"))

    assert response.status_code == status
    assert response.json()["code"] == code


def test_without_an_api_key_the_assistant_answers_503_and_never_calls_out(client, auth):
    # No fake injected: the test settings have an empty LLM_API_KEY (see conftest).
    response = client.post(URL, json={"message": "hello"}, headers=auth("sara@email.com"))

    assert response.status_code == 503
    assert response.json()["code"] == "ASSISTANT_NOT_CONFIGURED"