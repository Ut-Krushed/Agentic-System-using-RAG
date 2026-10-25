import hashlib
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from fastapi import UploadFile
from app.core.config import get_settings
from app.core.security import UserContext
from app.ingestion.chunker import chunk_segments
from app.ingestion.loaders import SUPPORTED_EXTENSIONS, extract_segments
from app.retrieval.embeddings import EmbeddingService
from app.retrieval.pinecone_store import PineconeStore
from app.schemas.documents import DocumentResponse, RetrievalSource

class DocumentService:
    def __init__(self, embeddings: EmbeddingService | None = None, store: PineconeStore | None = None) -> None:
        self.settings = get_settings(); self.embeddings = embeddings or EmbeddingService(); self.store = store or PineconeStore()
        self.settings.upload_dir.mkdir(parents=True, exist_ok=True); self.settings.database_path.parent.mkdir(parents=True, exist_ok=True); self._initialize_database()
    def _connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.settings.database_path); connection.row_factory = sqlite3.Row; return connection
    def _initialize_database(self) -> None:
        with closing(self._connection()) as connection, connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS documents (document_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, document_name TEXT NOT NULL, content_hash TEXT NOT NULL, storage_path TEXT NOT NULL, chunk_count INTEGER NOT NULL, document_version INTEGER NOT NULL, created_at TEXT NOT NULL, UNIQUE(tenant_id, content_hash))''')
    @staticmethod
    def _safe_filename(filename: str) -> str:
        result = re.sub(r"[^A-Za-z0-9._-]", "_", Path(filename).name)
        if not result or result in {".", ".."}: raise ValueError("Invalid filename.")
        return result
    async def ingest(self, upload: UploadFile, user: UserContext) -> DocumentResponse:
        filename = self._safe_filename(upload.filename or ""); suffix = Path(filename).suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS: raise ValueError("Only PDF, TXT, Markdown, and MD files are allowed.")
        content = await upload.read()
        if not content or len(content) > self.settings.max_upload_size_mb * 1024 * 1024: raise ValueError("The file is empty or exceeds the upload size limit.")
        content_hash = hashlib.sha256(content).hexdigest()
        with closing(self._connection()) as connection:
            existing = connection.execute("SELECT * FROM documents WHERE tenant_id=? AND content_hash=?", (user.tenant_id, content_hash)).fetchone()
        if existing: return self._response(existing, "already_indexed")
        document_id = str(uuid.uuid4()); storage_path = self.settings.upload_dir / f"{document_id}{suffix}"; storage_path.write_bytes(content)
        try:
            chunks = chunk_segments(extract_segments(storage_path, suffix), self.settings.chunk_size, self.settings.chunk_overlap)
            vectors = self.embeddings.embed([chunk.text for chunk in chunks]); now = datetime.now(UTC).isoformat()
            records = [{"id": f"{document_id}:{chunk.chunk_id}", "values": vector, "metadata": {"document_id": document_id, "chunk_id": chunk.chunk_id, "document_name": filename, "tenant_id": user.tenant_id, "access_scope": "tenant", "page_number": chunk.page_number, "uploaded_at": now, "document_version": 1, "source_type": "internal", "text": chunk.text}} for chunk, vector in zip(chunks, vectors, strict=True)]
            self.store.upsert(user.tenant_id, records)
        except Exception:
            storage_path.unlink(missing_ok=True); raise
        row = (document_id, user.tenant_id, filename, content_hash, str(storage_path), len(chunks), 1, now)
        with closing(self._connection()) as connection, connection: connection.execute("INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?, ?)", row)
        return DocumentResponse(document_id=document_id, document_name=filename, content_hash=content_hash, status="indexed", chunk_count=len(chunks), tenant_id=user.tenant_id, document_version=1)
    def list_documents(self, user: UserContext) -> list[DocumentResponse]:
        with closing(self._connection()) as connection: rows = connection.execute("SELECT * FROM documents WHERE tenant_id=? ORDER BY created_at DESC", (user.tenant_id,)).fetchall()
        return [self._response(row, "indexed") for row in rows]
    def delete(self, document_id: str, user: UserContext) -> None:
        with closing(self._connection()) as connection, connection:
            row = connection.execute("SELECT * FROM documents WHERE document_id=? AND tenant_id=?", (document_id, user.tenant_id)).fetchone()
            if not row: raise KeyError(document_id)
            self.store.delete_document(user.tenant_id, document_id); connection.execute("DELETE FROM documents WHERE document_id=? AND tenant_id=?", (document_id, user.tenant_id))
        Path(row["storage_path"]).unlink(missing_ok=True)
    def reindex(self, document_id: str, user: UserContext) -> DocumentResponse:
        with closing(self._connection()) as connection:
            row = connection.execute("SELECT * FROM documents WHERE document_id=? AND tenant_id=?", (document_id, user.tenant_id)).fetchone()
        if not row: raise KeyError(document_id)
        path = Path(row["storage_path"]); chunks = chunk_segments(extract_segments(path, path.suffix.lower()), self.settings.chunk_size, self.settings.chunk_overlap)
        version = row["document_version"] + 1; now = datetime.now(UTC).isoformat(); vectors = self.embeddings.embed([chunk.text for chunk in chunks])
        records = [{"id": f"{document_id}:{chunk.chunk_id}", "values": vector, "metadata": {"document_id": document_id, "chunk_id": chunk.chunk_id, "document_name": row["document_name"], "tenant_id": user.tenant_id, "access_scope": "tenant", "page_number": chunk.page_number, "uploaded_at": now, "document_version": version, "source_type": "internal", "text": chunk.text}} for chunk, vector in zip(chunks, vectors, strict=True)]
        self.store.delete_document(user.tenant_id, document_id); self.store.upsert(user.tenant_id, records)
        with closing(self._connection()) as connection, connection: connection.execute("UPDATE documents SET chunk_count=?, document_version=? WHERE document_id=? AND tenant_id=?", (len(chunks), version, document_id, user.tenant_id))
        with closing(self._connection()) as connection: updated = connection.execute("SELECT * FROM documents WHERE document_id=? AND tenant_id=?", (document_id, user.tenant_id)).fetchone()
        return self._response(updated, "indexed")
    def retrieve(self, query: str, user: UserContext) -> list[RetrievalSource]:
        vector = self.embeddings.embed([query])[0]; matches = self.store.query(user.tenant_id, vector, self.settings.retrieval_top_k)
        return [RetrievalSource(document_id=m.metadata["document_id"], document_name=m.metadata["document_name"], chunk_id=m.metadata["chunk_id"], page_number=m.metadata.get("page_number"), score=float(m.score), text=m.metadata["text"]) for m in matches]
    @staticmethod
    def _response(row: sqlite3.Row, status: str) -> DocumentResponse:
        return DocumentResponse(document_id=row["document_id"], document_name=row["document_name"], content_hash=row["content_hash"], status=status, chunk_count=row["chunk_count"], tenant_id=row["tenant_id"], document_version=row["document_version"])



