from fastapi import Depends

from app.assistant.llm_client import LLMClient
from app.assistant.openai_compatible_client import OpenAICompatibleClient
from app.assistant.service import AssistantService
from app.assistant.service_impl import AssistantServiceImpl
from app.core.config import Settings, get_settings

def get_llm_client(settings: Settings = Depends(get_settings)) -> LLMClient:
    return OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key.get_secret_value(),
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        top_p=settings.llm_temperature,
        max_tokens=settings.llm_max_output_tokens,
        reasoning_effort=settings.llm_reasoning_effort,
        timeout=settings.llm_timeout_seconds,
    )
    
def get_assistant_service(client: LLMClient = Depends(get_llm_client)) -> AssistantService:
    return AssistantServiceImpl(client)