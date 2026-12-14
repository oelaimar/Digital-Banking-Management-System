from fastapi import FastAPI
from app.core.exception_handlers import register_exception_handlers


app = FastAPI(title="Digital Banking Management System", version="0.1.0")

register_exception_handlers(app)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}