import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

import os
print(os.getcwd())

from app.core.exceptions import DBMSException

logger = logging.getLogger(__name__)

def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"code" : code, "message": message})

def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DBMSException)
    async def handle_dbms(request: Request, exc: DBMSException):
        return error_response(exc.status_code, exc.code, exc.message)
    
    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError):
        message = "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()
        )
        return error_response(422, "VALIDATION_ERROR", message)
    
    @app.exception_handler(HTTPException)
    async def handle_http(request: Request, exc: HTTPException):
        return error_response(exc.status_code, "HTTP_ERROR", str(exc.detail))
    
    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception):
        logger.error("Unexpected error on %s", request.url.path, exc_info=exc)
        return error_response(500, "INTERNAL_ERROR", "An internal error occurred")