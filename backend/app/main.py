from fastapi import FastAPI

from app.core.config import get_settings
from app.modules.assistant.router import router as assistant_router
from app.modules.catalog.router import router as catalog_router
from app.modules.voice.router import router as voice_router

app = FastAPI(title=get_settings().app_name)
app.include_router(assistant_router)
app.include_router(catalog_router)
app.include_router(voice_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
