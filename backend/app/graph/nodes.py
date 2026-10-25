from typing import Callable, Literal
from app.agents.answer_generator import AnswerGenerator
from app.agents.grader import RetrievalGrader
from app.agents.provenance import ProvenanceValidator
from app.agents.query_rewriter import QueryRewriter
from app.agents.router import RouterAgent
from app.agents.web_evaluator import WebEvidenceEvaluator
from app.core.config import get_settings
from app.schemas.agents import Confidence, Route
from app.schemas.documents import RetrievalSource
from app.services.document_service import DocumentService
from app.services.tavily_search import TavilySearchService
from app.graph.state import AgentState

class GraphNodes:
    def __init__(self, router: RouterAgent, grader: RetrievalGrader, rewriter: QueryRewriter, documents: DocumentService, tavily_factory: Callable[[], TavilySearchService], web_evaluator: WebEvidenceEvaluator, answer_generator: AnswerGenerator, provenance: ProvenanceValidator) -> None:
        self.router, self.grader, self.rewriter, self.documents = router, grader, rewriter, documents; self.tavily_factory, self.web_evaluator = tavily_factory, web_evaluator; self.answer_generator, self.provenance = answer_generator, provenance
    def route(self, state: AgentState) -> dict:
        try: decision = self.router.route(state["original_query"])
        except Exception as exc:
            decision = self.router.fallback(state["original_query"]); return {"route": decision.route.value, "routing_reason": decision.reason, "external_fallback_allowed": False, "active_query": state["original_query"], "errors": [f"Router fallback: {type(exc).__name__}"]}
        return {"route": decision.route.value, "routing_reason": decision.reason, "external_fallback_allowed": decision.external_fallback_allowed, "active_query": state["original_query"]}
    def retrieve(self, state: AgentState) -> dict:
        try: return {"retrieved_documents": self.documents.retrieve(state["active_query"], state["authenticated_user"])}
        except Exception as exc: return {"retrieved_documents": [], "errors": [f"Retrieval failed: {type(exc).__name__}"]}
    def grade(self, state: AgentState) -> dict:
        evidence: list[RetrievalSource] = []; errors: list[str] = []
        for document in state.get("retrieved_documents", []):
            try:
                if self.grader.grade(state["original_query"], document.text).relevant: evidence.append(document)
            except Exception as exc: errors.append(f"Grading failed: {type(exc).__name__}")
        return {"graded_documents": evidence, "errors": errors}
    def rewrite(self, state: AgentState) -> dict:
        try:
            result = self.rewriter.rewrite(state["original_query"]); return {"active_query": result.rewritten_query, "rewritten_query": result.rewritten_query, "retry_count": state["retry_count"] + 1}
        except Exception as exc: return {"retry_count": get_settings().max_retrieval_retries, "errors": [f"Rewrite failed: {type(exc).__name__}"]}
    def web_search(self, state: AgentState) -> dict:
        try: return {"web_search_results": self.tavily_factory().search(state["active_query"])}
        except Exception as exc: return {"web_search_results": [], "errors": [f"Web search failed: {type(exc).__name__}"]}
    def evaluate_web(self, state: AgentState) -> dict:
        evidence = []; errors: list[str] = []
        for source in state.get("web_search_results", []):
            try:
                if self.web_evaluator.evaluate(state["original_query"], source.title, source.url, source.excerpt).relevant: evidence.append(source)
            except Exception as exc: errors.append(f"Web evidence evaluation failed: {type(exc).__name__}")
        return {"validated_web_results": evidence, "errors": errors}
    def generate_answer(self, state: AgentState) -> dict:
        internal = state.get("graded_documents", []); external = state.get("validated_web_results", []); direct = state.get("route") == Route.DIRECT.value
        evidence = [(f"internal:{item.document_id}:{item.chunk_id}", item.text) for item in internal] + [(f"external:{item.url}", item.excerpt) for item in external]
        try:
            draft = self.answer_generator.generate(state["original_query"], evidence, direct); return {"answer": draft.answer, "confidence": draft.confidence, "_draft": draft}
        except Exception as exc: return {"answer": "I could not generate a verified answer.", "confidence": Confidence.LOW, "insufficient_evidence": True, "errors": [f"Answer generation failed: {type(exc).__name__}"]}
    def validate_provenance(self, state: AgentState) -> dict:
        draft = state.get("_draft")
        if draft is None: return {"status": "insufficient_evidence", "answer": state.get("answer", "I could not verify an answer."), "confidence": Confidence.LOW, "citations": [], "insufficient_evidence": True}
        result = self.provenance.validate(draft, state.get("graded_documents", []), state.get("validated_web_results", []), state.get("route") == Route.DIRECT.value)
        return {"status": "answer_ready" if not result.insufficient_evidence else "insufficient_evidence", "answer": result.answer, "confidence": result.confidence, "citations": result.citations, "insufficient_evidence": result.insufficient_evidence}
    @staticmethod
    def after_router(state: AgentState) -> Literal["retrieve", "generate", "web_search"]: return {Route.INTERNAL.value: "retrieve", Route.DIRECT.value: "generate", Route.EXTERNAL.value: "web_search"}.get(state.get("route"), "generate")
    @staticmethod
    def after_grading(state: AgentState) -> Literal["generate", "rewrite", "web_search", "insufficient"]:
        if state.get("graded_documents"): return "generate"
        if state.get("retry_count", 0) < get_settings().max_retrieval_retries: return "rewrite"
        return "web_search" if state.get("external_fallback_allowed", False) else "insufficient"
    @staticmethod
    def after_web_evaluation(state: AgentState) -> Literal["generate", "insufficient"]: return "generate" if state.get("validated_web_results") else "insufficient"
    @staticmethod
    def insufficient(_: AgentState) -> dict: return {"status": "insufficient_evidence", "answer": "I could not verify an answer from the available evidence.", "confidence": Confidence.LOW, "citations": [], "insufficient_evidence": True}
