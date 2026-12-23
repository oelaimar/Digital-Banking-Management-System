import logging
from fastapi import FastAPI

from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging_config import setup_logging


setup_logging(get_settings().log_level)
logger = logging.getLogger(__name__)

app = FastAPI(title="Digital Banking Management System", version="0.1.0")

register_exception_handlers(app)
logger.info("Application configured")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


from app.users.router import router as users_router
app.include_router(users_router)

from app.assignments.router import router as assignments_router
app.include_router(assignments_router)

from app.assignments.router import manager_router
app.include_router(manager_router)

from app.accounts.router import router as accounts_router
app.include_router(accounts_router)

from app.transactions.router import router as transactions_router
app.include_router(transactions_router)

from app.audit.router import router as audit_router
app.include_router(audit_router)

from app.auth.router import router as auth_router
app.include_router(auth_router)

from app.assistant.router import router as assistant_router
app.include_router(assistant_router)