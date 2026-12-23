import json

import httpx
import pytest

from app.assistant.exceptions import (
    AssistantNotConfiguredError,
    AssistantProviderAuthError,
    AssistantRateLimitError,
    AssistantTimeoutError,
    AssistantUnavailableError,
)
from app.assistant.openai_compatible_client import OpenAICompatibleClient


def make_client(handler, api_key="test-key", reasoning_effort=None):
    return OpenAICompatibleClient(
        base_url="https://llm.test/v1/",
        api_key=api_key,
        model="test-model",
        temperature=0.3,
        top_p=0.9,
        max_tokens=256,
        reasoning_effort=reasoning_effort,
        timeout=5,
        transport=httpx.MockTransport(handler),
    )


def ok(content):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_sends_the_expected_request():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return ok("  Hello  ")

    answer = make_client(handler).generate("SYSTEM", "QUESTION")

    assert answer == "Hello"
    assert seen["url"] == "https://llm.test/v1/chat/completions"
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"]["model"] == "test-model"
    assert seen["body"]["messages"] == [
        {"role": "system", "content": "SYSTEM"},
        {"role": "user", "content": "QUESTION"},
    ]
    assert seen["body"]["temperature"] == 0.3
    assert seen["body"]["top_p"] == 0.9
    assert seen["body"]["max_tokens"] == 256
    assert "reasoning_effort" not in seen["body"]


def test_sends_reasoning_effort_only_when_configured():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return ok("x")

    make_client(handler, reasoning_effort="low").generate("S", "Q")

    assert seen["body"]["reasoning_effort"] == "low"


def test_without_api_key_the_provider_is_never_called():
    def handler(request):
        raise AssertionError("the provider must not be called")

    with pytest.raises(AssistantNotConfiguredError):
        make_client(handler, api_key="").generate("S", "Q")


@pytest.mark.parametrize(
    "status, expected",
    [
        (401, AssistantProviderAuthError),
        (403, AssistantProviderAuthError),
        (429, AssistantRateLimitError),
        (400, AssistantUnavailableError),
        (404, AssistantUnavailableError),
        (500, AssistantUnavailableError),
        (503, AssistantUnavailableError),
    ],
)
def test_provider_error_status_is_mapped(status, expected):
    client = make_client(lambda request: httpx.Response(status, json={"error": "x"}))

    with pytest.raises(expected):
        client.generate("S", "Q")


def test_timeout_is_mapped():
    def handler(request):
        raise httpx.ReadTimeout("too slow")

    with pytest.raises(AssistantTimeoutError):
        make_client(handler).generate("S", "Q")


def test_network_error_is_mapped():
    def handler(request):
        raise httpx.ConnectError("unreachable")

    with pytest.raises(AssistantUnavailableError):
        make_client(handler).generate("S", "Q")


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"choices": []},
        {"choices": [{}]},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": "   "}}]},
    ],
)
def test_unexpected_response_shape_is_mapped(body):
    client = make_client(lambda request: httpx.Response(200, json=body))

    with pytest.raises(AssistantUnavailableError):
        client.generate("S", "Q")


def test_non_json_response_is_mapped():
    client = make_client(lambda request: httpx.Response(200, text="not json"))

    with pytest.raises(AssistantUnavailableError):
        client.generate("S", "Q")