from app.assistant.llm_client import LLMClient
from app.assistant.prompts import build_system_prompt
from app.assistant.schemas import AssistantRequest, AssistantResponse
from app.assistant.service import AssistantService
from app.users.schemas import UserRead

class AssistantServiceImpl(AssistantService):
    def __init__(self, client: LLMClient) -> None:
        self._client = client
    
    def ask(self, actor: UserRead, data: AssistantRequest) -> AssistantResponse:
        system_prompt = build_system_prompt(actor.role.value)
        answer = self._client.generate(system_prompt, data.message)
        return AssistantResponse(answer=answer)