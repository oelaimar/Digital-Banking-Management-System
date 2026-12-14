from fastapi import FastAPI

app = FastAPI(title="Digital Banking Management System", version="0.1.0")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}