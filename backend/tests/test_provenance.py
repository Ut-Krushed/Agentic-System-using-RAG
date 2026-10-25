from app.agents.provenance import ProvenanceValidator
from app.schemas.agents import AnswerDraft, Confidence
from app.schemas.chat import ExternalSource
from app.schemas.documents import RetrievalSource

def test_provenance_maps_only_real_internal_evidence() -> None:
    source = RetrievalSource(document_id="doc-1", document_name="policy.pdf", chunk_id=2, page_number=4, score=0.9, text="Twenty days leave.")
    result = ProvenanceValidator().validate(AnswerDraft(answer="Twenty days.", citation_ids=["internal:doc-1:2"], confidence=Confidence.HIGH), [source], [])
    assert not result.insufficient_evidence
    assert result.citations[0].document_id == "doc-1"

def test_provenance_rejects_fabricated_citation() -> None:
    result = ProvenanceValidator().validate(AnswerDraft(answer="Claim", citation_ids=["external:https://made-up.example"], confidence=Confidence.HIGH), [], [ExternalSource(title="Real", url="https://example.com", excerpt="Evidence")])
    assert result.insufficient_evidence
    assert result.citations == []
