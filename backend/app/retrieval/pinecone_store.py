from typing import Any
from app.core.config import get_settings
from app.retrieval.embeddings import ProviderConfigurationError

class PineconeStore:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.pinecone_api_key: raise ProviderConfigurationError("PINECONE_API_KEY is not configured.")
        try:
            from pinecone import Pinecone
        except ImportError as exc:
            raise ProviderConfigurationError("Pinecone SDK is not installed.") from exc
        self.index = Pinecone(api_key=settings.pinecone_api_key).Index(settings.pinecone_index_name)
    @staticmethod
    def namespace(tenant_id: str) -> str: return f"tenant:{tenant_id}"
    def upsert(self, tenant_id: str, vectors: list[dict[str, Any]]) -> None: self.index.upsert(vectors=vectors, namespace=self.namespace(tenant_id))
    def delete_document(self, tenant_id: str, document_id: str) -> None: self.index.delete(filter={"document_id": {"$eq": document_id}}, namespace=self.namespace(tenant_id))
    def query(self, tenant_id: str, vector: list[float], top_k: int) -> list[Any]:
        result = self.index.query(vector=vector, top_k=top_k, include_metadata=True, filter={"tenant_id": {"$eq": tenant_id}}, namespace=self.namespace(tenant_id))
        return result.matches