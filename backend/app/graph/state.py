from typing import TypedDict
from app.core.security import UserContext
from app.schemas.agents import AnswerDraft, Confidence
from app.schemas.chat import Citation, ExternalSource
from app.schemas.documents import RetrievalSource
class AgentState(TypedDict, total=False):
    original_query: str; active_query: str; authenticated_user: UserContext; route: str; routing_reason: str; external_fallback_allowed: bool; rewritten_query: str | None
    retrieved_documents: list[RetrievalSource]; graded_documents: list[RetrievalSource]; web_search_results: list[ExternalSource]; validated_web_results: list[ExternalSource]
    retry_count: int; _draft: AnswerDraft; status: str; answer: str; confidence: Confidence; citations: list[Citation]; insufficient_evidence: bool; errors: list[str]

