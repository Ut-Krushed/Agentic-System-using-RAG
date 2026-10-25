from io import BytesIO
from pathlib import Path
from fastapi import UploadFile
from app.core.config import Settings
from app.core.security import UserContext
from app.services.document_service import DocumentService

class FakeEmbeddings:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[float(index), 1.0] for index, _ in enumerate(texts)]

class FakeStore:
    def __init__(self) -> None:
        self.upserts: list[tuple[str, list[dict]]] = []
    def upsert(self, tenant_id: str, vectors: list[dict]) -> None:
        self.upserts.append((tenant_id, vectors))
    def delete_document(self, tenant_id: str, document_id: str) -> None:
        pass

def test_ingestion_deduplicates_within_tenant_and_keeps_tenants_separate(tmp_path: Path) -> None:
    service = DocumentService(embeddings=FakeEmbeddings(), store=FakeStore())
    service.settings = Settings(database_path=tmp_path / "documents.sqlite3", upload_dir=tmp_path / "uploads")
    service.settings.upload_dir.mkdir()
    service._initialize_database()
    upload = UploadFile(filename="policy.txt", file=BytesIO(b"Leave policy: twenty days."))
    first = __import__("asyncio").run(service.ingest(upload, UserContext("tenant-a", "user-a", frozenset())))
    duplicate = __import__("asyncio").run(service.ingest(UploadFile(filename="copy.txt", file=BytesIO(b"Leave policy: twenty days.")), UserContext("tenant-a", "user-a", frozenset())))
    other_tenant = __import__("asyncio").run(service.ingest(UploadFile(filename="policy.txt", file=BytesIO(b"Leave policy: twenty days.")), UserContext("tenant-b", "user-b", frozenset())))
    assert first.status == "indexed"
    assert duplicate.status == "already_indexed"
    assert other_tenant.status == "indexed"
    assert {tenant for tenant, _ in service.store.upserts} == {"tenant-a", "tenant-b"}