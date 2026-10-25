from functools import lru_cache
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from app.core.security import UserContext, get_current_user, require_admin
from app.retrieval.embeddings import ProviderConfigurationError
from app.schemas.documents import DocumentListResponse, DocumentResponse, RetrievalResponse
from app.services.document_service import DocumentService

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

@lru_cache
def get_document_service() -> DocumentService:
    try:
        return DocumentService()
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Document services are not configured.") from exc

def service_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Document processing failed.")

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...), user: UserContext = Depends(require_admin), service: DocumentService = Depends(get_document_service)) -> DocumentResponse:
    try:
        return await service.ingest(file, user)
    except HTTPException:
        raise
    except Exception as exc:
        raise service_error(exc) from exc

@router.get("", response_model=DocumentListResponse)
def list_documents(user: UserContext = Depends(get_current_user), service: DocumentService = Depends(get_document_service)) -> DocumentListResponse:
    items = service.list_documents(user)
    return DocumentListResponse(items=items, total=len(items))

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, user: UserContext = Depends(require_admin), service: DocumentService = Depends(get_document_service)) -> None:
    try:
        service.delete(document_id, user)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Document services are not configured.") from exc

@router.post("/{document_id}/reindex", response_model=DocumentResponse)
def reindex_document(document_id: str, user: UserContext = Depends(require_admin), service: DocumentService = Depends(get_document_service)) -> DocumentResponse:
    try: return service.reindex(document_id, user)
    except KeyError as exc: raise HTTPException(status_code=404, detail="Document not found.") from exc
    except ProviderConfigurationError as exc: raise HTTPException(status_code=503, detail="Document services are not configured.") from exc
@router.get("/search", response_model=RetrievalResponse)
def search_documents(query: str = Query(min_length=3, max_length=1000), user: UserContext = Depends(get_current_user), service: DocumentService = Depends(get_document_service)) -> RetrievalResponse:
    try:
        return RetrievalResponse(query=query, sources=service.retrieve(query, user))
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Document services are not configured.") from exc

