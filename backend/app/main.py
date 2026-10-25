import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.documents import router as documents_router
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.core.observability import enforce_rate_limit, metrics
from app.core.security import initialize_users
from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.core.config import get_settings

@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_users()
    logging.getLogger(__name__).info("API startup complete")
    yield
    logging.getLogger(__name__).info("API shutdown complete")

settings = get_settings()
app = FastAPI(title="Enterprise Agentic RAG API", version="0.2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type", "X-Request-ID"])

@app.middleware("http")
async def add_request_id(request: Request, call_next):
    enforce_rate_limit(request)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_upload_size_mb * 1024 * 1024:
        return JSONResponse(status_code=413, content={"detail": "Request body exceeds the allowed size."})
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    import time
    started = time.perf_counter()
    response = await call_next(request)
    metrics.record(response.status_code, time.perf_counter() - started)
    response.headers["X-Request-ID"] = request_id
    return response

@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logging.getLogger(__name__).exception("Unhandled request failure", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(documents_router)
app.include_router(chat_router)



