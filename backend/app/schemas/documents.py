from pydantic import BaseModel, Field

class DocumentResponse(BaseModel):
    document_id: str
    document_name: str
    content_hash: str
    status: str
    chunk_count: int
    tenant_id: str
    document_version: int

class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int

class RetrievalSource(BaseModel):
    document_id: str
    document_name: str
    chunk_id: int
    page_number: int | None = None
    score: float
    text: str

class RetrievalResponse(BaseModel):
    query: str
    sources: list[RetrievalSource] = Field(default_factory=list)