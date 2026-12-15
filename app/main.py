import logging
from fastapi import FastAPI

from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging_config import setup_logging

from app.users.router import router as users_router

setup_logging(get_settings().log_level)
logger = logging.getLogger(__name__)

app = FastAPI(title="Digital Banking Management System", version="0.1.0")

register_exception_handlers(app)
logger.info("Application configured")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

app.include_router(users_router)