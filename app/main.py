"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.triage import router as triage_router
from app.utils.errors import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Shutdown: close DB connections etc. if needed


app = FastAPI(
    title="AI Support Triage Assistant",
    description="V1: Synchronous triage for support tickets",
    version="0.1.0",
    lifespan=lifespan,
)

register_exception_handlers(app)
app.include_router(triage_router, prefix="/triage", tags=["triage"])


@app.get("/health")
def health():
    return {"status": "ok"}
