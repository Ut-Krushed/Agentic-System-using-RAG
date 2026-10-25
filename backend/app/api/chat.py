from functools import lru_cache
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from app.agents.answer_generator import AnswerGenerator
from app.agents.grader import RetrievalGrader
from app.agents.provenance import ProvenanceValidator
from app.agents.llm import StructuredLLM
from app.agents.query_rewriter import QueryRewriter
from app.agents.router import RouterAgent
from app.agents.web_evaluator import WebEvidenceEvaluator
from app.api.documents import get_document_service
from app.core.config import get_settings
from app.core.security import UserContext, get_current_user
from app.graph.nodes import GraphNodes
from app.retrieval.embeddings import ProviderConfigurationError
from app.schemas.chat import ChatRequest, ChatWorkflowResponse
from app.services.tavily_search import TavilySearchService

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])

@lru_cache
def get_workflow() -> Any:
    try:
        from app.graph.workflow import AgenticWorkflow
        llm = StructuredLLM()
        return AgenticWorkflow(GraphNodes(RouterAgent(llm), RetrievalGrader(llm), QueryRewriter(llm), get_document_service(), TavilySearchService, WebEvidenceEvaluator(llm), AnswerGenerator(llm), ProvenanceValidator()))
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="AI and retrieval services are not configured.") from exc
    except ImportError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Agent workflow dependencies are not installed.") from exc

@router.post("", response_model=ChatWorkflowResponse)
def run_chat(request: ChatRequest, user: UserContext = Depends(get_current_user), workflow: Any = Depends(get_workflow)) -> ChatWorkflowResponse:
    try: result = workflow.invoke(request.query, user, get_settings().max_retrieval_retries)
    except Exception as exc: raise HTTPException(status_code=502, detail="Agent workflow could not complete safely.") from exc
    return ChatWorkflowResponse(original_query=result["original_query"], route=result.get("route", "direct"), routing_reason=result.get("routing_reason", ""), rewritten_query=result.get("rewritten_query"), retry_count=result.get("retry_count", 0), status=result.get("status", "insufficient_evidence"), answer=result.get("answer", "I could not verify an answer from the available evidence."), confidence=result.get("confidence", "low"), citations=result.get("citations", []), evidence=result.get("graded_documents", []), web_evidence=result.get("validated_web_results", []), insufficient_evidence=result.get("insufficient_evidence", True))



