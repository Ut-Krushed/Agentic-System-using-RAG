from types import SimpleNamespace
from app.graph.nodes import GraphNodes
from app.schemas.agents import EvidenceDecision
from app.schemas.chat import ExternalSource
from app.schemas.documents import RetrievalSource
from app.services.document_service import DocumentService
from app.core.security import UserContext

class FakeEmbeddings:
    def embed(self, texts): return [[0.1, 0.2] for _ in texts]
class TenantCheckingStore:
    def __init__(self): self.tenant = None
    def query(self, tenant_id, vector, top_k):
        self.tenant = tenant_id
        return [SimpleNamespace(score=0.9, metadata={"document_id":"doc-a","document_name":"policy.txt","chunk_id":0,"page_number":None,"text":"Tenant-specific policy"})]
    def upsert(self, *_): pass
    def delete_document(self, *_): pass
class RelevantWebEvaluator:
    def evaluate(self, *_): return EvidenceDecision(relevant=True, reason="Supports the question")

def test_retrieval_passes_authenticated_tenant_to_store() -> None:
    store = TenantCheckingStore(); service = DocumentService(embeddings=FakeEmbeddings(), store=store)
    results = service.retrieve("policy", UserContext("tenant-a", "employee-a", frozenset({"employee"})))
    assert store.tenant == "tenant-a"
    assert results[0].document_id == "doc-a"

def test_external_evidence_is_preserved_only_after_evaluation() -> None:
    node = object.__new__(GraphNodes); node.web_evaluator = RelevantWebEvaluator()
    source = ExternalSource(title="Official release", url="https://example.com/releases", excerpt="Version details")
    result = node.evaluate_web({"original_query":"Current release", "web_search_results":[source]})
    assert result["validated_web_results"] == [source]
