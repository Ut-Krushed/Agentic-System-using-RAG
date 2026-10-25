from fastapi import APIRouter
from app.core.config import get_settings
from app.schemas.system import HealthResponse

router = APIRouter(tags=["system"])

@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Liveness endpoint that deliberately exposes no secret configuration."""
    settings = get_settings()
    return HealthResponse(status="ok", service="agentic-rag-api", environment=settings.environment)