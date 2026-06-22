from fastapi import APIRouter, Depends, Header, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from data.database import get_db
from shared.schemas.base import APIEnvelope
from data.models.knowledge import KnowledgeDocument
from services.knowledge.embeddings import knowledge_embedder
import uuid

router = APIRouter()

@router.post("/upload")
async def upload_document(file: UploadFile = File(...), x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    content_bytes = await file.read()

    # Extract text based on file type
    text = ""
    if file.filename.endswith(".pdf"):
        try:
            import io
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content_bytes))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            text = content_bytes.decode("utf-8", errors="ignore")
    else:
        text = content_bytes.decode("utf-8", errors="ignore")

    doc_id = str(uuid.uuid4())
    doc = KnowledgeDocument(
        id=doc_id, tenant_id=x_tenant_id,
        filename=file.filename,
        file_type=file.content_type or "application/pdf",
        file_size_bytes=len(content_bytes),
        chunks_count=0, is_active=True
    )
    db.add(doc)
    await db.flush()

    # Process embeddings
    chunks_count = 0
    if text.strip():
        chunks_count = await knowledge_embedder.process_document(text, file.filename, x_tenant_id, doc_id)
        await db.execute(
            update(KnowledgeDocument)
            .where(KnowledgeDocument.id == doc_id)
            .values(chunks_count=chunks_count)
        )

    return APIEnvelope.ok({
        "document_id": doc_id,
        "filename": file.filename,
        "chunks": chunks_count,
        "status": "indexed"
    })

@router.get("")
async def list_documents(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(KnowledgeDocument)
        .where(KnowledgeDocument.tenant_id == x_tenant_id)
        .where(KnowledgeDocument.is_active == True)
    )
    docs = result.scalars().all()
    return APIEnvelope.ok({
        "documents": [{
            "id": d.id,
            "filename": d.filename,
            "chunks": d.chunks_count,
            "size": d.file_size_bytes,
            "active": d.is_active,
            "created_at": str(d.created_at)
        } for d in docs]
    })

@router.delete("/{doc_id}")
async def delete_document(doc_id: str, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    await db.execute(
        update(KnowledgeDocument)
        .where(KnowledgeDocument.id == doc_id)
        .values(is_active=False)
    )
    return APIEnvelope.ok({"deleted": True})