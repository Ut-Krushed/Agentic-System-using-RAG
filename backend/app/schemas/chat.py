from pydantic import BaseModel, Field
from app.schemas.agents import Confidence
from app.schemas.documents import RetrievalSource

class ExternalSource(BaseModel):
    title: str; url: str; excerpt: str = Field(max_length=12000); score: float | None = None
class Citation(BaseModel):
    source_type: str
    document_id: str | None = None
    document_name: str | None = None
    page_number: int | None = None
    title: str | None = None
    url: str | None = None
class ChatRequest(BaseModel): query: str = Field(min_length=3, max_length=1000)
class ChatWorkflowResponse(BaseModel):
    original_query: str; route: str; routing_reason: str; rewritten_query: str | None = None; retry_count: int = 0
    status: str; answer: str; confidence: Confidence = Confidence.LOW; citations: list[Citation] = Field(default_factory=list)
    evidence: list[RetrievalSource] = Field(default_factory=list); web_evidence: list[ExternalSource] = Field(default_factory=list)
    insufficient_evidence: bool = False
