from dataclasses import dataclass
from app.schemas.agents import AnswerDraft, Confidence
from app.schemas.chat import Citation, ExternalSource
from app.schemas.documents import RetrievalSource

@dataclass(frozen=True)
class ProvenanceResult:
    answer: str; confidence: Confidence; citations: list[Citation]; insufficient_evidence: bool; error: str | None = None

class ProvenanceValidator:
    """Maps model citation IDs to evidence records the server already trusts."""
    def validate(self, draft: AnswerDraft, internal: list[RetrievalSource], external: list[ExternalSource], direct_reasoning: bool = False) -> ProvenanceResult:
        registry: dict[str, Citation] = {}
        for item in internal:
            registry[f"internal:{item.document_id}:{item.chunk_id}"] = Citation(source_type="internal", document_id=item.document_id, document_name=item.document_name, page_number=item.page_number)
        for item in external:
            registry[f"external:{item.url}"] = Citation(source_type="external", title=item.title, url=item.url)
        if draft.insufficient_evidence:
            return ProvenanceResult(draft.answer, Confidence.LOW, [], True)
        if direct_reasoning:
            if draft.citation_ids: return ProvenanceResult("I could not verify this response safely.", Confidence.LOW, [], True, "Direct reasoning cannot cite unavailable evidence.")
            return ProvenanceResult(draft.answer, draft.confidence, [], False)
        if not registry or not draft.citation_ids:
            return ProvenanceResult("I could not verify an answer from the available evidence.", Confidence.LOW, [], True, "Missing evidence citations.")
        if any(source_id not in registry for source_id in draft.citation_ids):
            return ProvenanceResult("I could not verify an answer from the available evidence.", Confidence.LOW, [], True, "Invalid evidence citation.")
        citations: list[Citation] = []; seen: set[str] = set()
        for source_id in draft.citation_ids:
            if source_id not in seen: citations.append(registry[source_id]); seen.add(source_id)
        return ProvenanceResult(draft.answer, draft.confidence, citations, False)
