import logging

import httpx

from app.assistant.exceptions import (
    AssistantNotConfiguredError,
    AssistantProviderAuthError,
    AssistantRateLimitError,
    AssistantTimeoutError,
    AssistantUnavailableError,
)
from app.assistant.llm_client import LLMClient

logger = logging.getLogger(__name__)

class OpenAICompatibleClient(LLMClient):
    
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float,
        top_p: float,
        max_tokens: int,
        reasoning_effort: str | None = None,
        timeout: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._temperature = temperature
        self._top_p = top_p
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._transport = transport
        self._reasoning_effort = reasoning_effort
        
    def generate(self, system_prompt, user_message) -> str:
        if not self._api_key:
            raise AssistantNotConfiguredError
        
        payload = {
            "model": self._model,
            "messages": [
                {"role" : "system", "content" : system_prompt},
                {"role" : "user", "content" : user_message},
            ],
            "temperature" : self._temperature,
            "top_p" : self._top_p,
            "max_tokens" : self._max_tokens
        }
        if self._reasoning_effort:
            payload["reasoning_effort"] = self._reasoning_effort
            
        headers = {"Authorization" : f"Bearer {self._api_key}"}
        
        try:
            with httpx.Client(timeout=self._timeout, transport=self._transport) as http:
                response = http.post(
                    f"{self._base_url}/chat/completions", json=payload, headers=headers
                )
        except httpx.TimeoutException as exc:
            logger.warning("LLM request timed out")
            raise AssistantTimeoutError() from exc
        except httpx.HTTPError as exc:
            logger.warning("LLM request failed: %s", type(exc).__name__)
            raise AssistantUnavailableError() from exc
        
        self._check_status(response)
        return self._extract_answer(response)
    
    @staticmethod
    def _check_status(response: httpx.Response) -> None:
        if response.is_success:
            return
        logger.warning(
            "LLM provider answered with status %s: %s",
            response.status_code,
            response.text[:300],
        )
        
        if response.status_code in (401, 403):
            raise AssistantProviderAuthError()
        if response.status_code == 429:
            raise AssistantRateLimitError()
        raise AssistantUnavailableError()
    
    @staticmethod
    def _extract_answer(response: httpx.Response) -> str:
        try:
            answer = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            logger.warning("LLM provider returned an unexpected response shape")
            raise AssistantUnavailableError() from exc
        if not isinstance(answer, str) or not answer.strip():
            raise AssistantUnavailableError()
        return answer.strip()