from abc import ABC, abstractmethod

from app.assistant.schemas import AssistantRequest, AssistantResponse
from app.users.schemas import UserRead

class AssistantService(ABC):
    @abstractmethod
    def ask(self, actor: UserRead, data: AssistantRequest) -> AssistantResponse: ...