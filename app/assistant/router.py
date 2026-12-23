from fastapi import APIRouter, Depends

from app.assistant.dependencies import get_assistant_service
from app.assistant.schemas import AssistantRequest, AssistantResponse
from app.assistant.service import AssistantService
from app.auth.dependencies import get_current_user
from app.users.schemas import UserRead

router = APIRouter(prefix="/assistant", tags=["assistant"])

@router.post("/chat", response_model=AssistantResponse)
def chat(
    data: AssistantRequest,
    current_user: UserRead = Depends(get_current_user),
    service: AssistantService = Depends(get_assistant_service),
):
    return service.ask(current_user, data)