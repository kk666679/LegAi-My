from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy import text as sql_text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.document import DocumentRecord

log = get_logger(__name__)


class DocumentIngestionError(Exception):
    """Raised when document ingestion fails."""
    pass


class DocumentService:
    """Complete document ingestion pipeline: upload → extract → chunk → persist."""

    MAX_CHUNK_CHARS = 2000
    CHUNK_OVERLAP_CHARS = 200
    MAX_BODY_CHARS = 500000
    MAX_UPLOAD_BYTES = 25 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.txt', '.md', '.html', '.htm', '.rtf'}
    ALLOWED_CONTENT_TYPES = {
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/msword',
        'text/plain',
        'text/markdown',
        'text/html',
        'application/rtf',
        'text/rtf',
        'application/octet-stream',  # some browsers; extension check still applies
    }

    @staticmethod
    def _detect_file_type(filename: str, content_type: str | None) -> tuple[str, str]:
        ext = Path(filename).suffix.lower() if filename else ""
        ct = (content_type or "").lower()

        if ext == ".pdf" or ct == "application/pdf":
            return "pdf", "pdf"
        if ext in (".docx", ".doc") or "word" in ct:
            return "docx", "docx"
        if ext in (".txt", ".md") or ct.startswith("text/"):
            return "text", "text"
        if ext in (".html", ".htm") or ct == "text/html":
            return "html", "html"
        return "unknown", "text"

    @staticmethod
    def _extract_text(content: bytes, file_type: str, filename: str) -> tuple[str, dict[str, Any]]:
        meta: dict[str, Any] = {"extraction_method": file_type, "filename": filename}

        if file_type == "pdf":
            try:
                import pdfplumber  # type: ignore[reportMissingImports]
                text_parts = []
                page_count = 0
                with pdfplumber.open(io.BytesIO(content)) as pdf:
                    page_count = len(pdf.pages)
                    for i, page in enumerate(pdf.pages):
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(f"[Page {i+1}]\n{page_text}")
                        else:
                            # Try OCR for scanned pages
                            try:
                                import pytesseract  # type: ignore[reportMissingImports]
                                img = page.to_image(resolution=300)
                                ocr_text = pytesseract.image_to_string(img.original)
                                if ocr_text.strip():
                                    text_parts.append(f"[Page {i+1} (OCR)]\n{ocr_text}")
                                    meta["ocr_used"] = True
                            except Exception:
                                pass
                meta["page_count"] = page_count
                if text_parts:
                    return "\n\n".join(text_parts), meta
                # Full OCR fallback
                try:
                    import pdf2image  # type: ignore[reportMissingImports]
                    import pytesseract  # type: ignore[reportMissingImports]
                    images = pdf2image.convert_from_bytes(content)
                    ocr_parts = []
                    for i, img in enumerate(images):
                        ocr_text = pytesseract.image_to_string(img)
                        ocr_parts.append(f"[Page {i+1} (OCR)]\n{ocr_text}")
                    meta["page_count"] = len(images)
                    meta["ocr_used"] = True
                    return "\n\n".join(ocr_parts), meta
                except Exception as e:
                    log.warning("ocr_fallback_failed", filename=filename, error=str(e))
                return content.decode("utf-8", errors="ignore"), meta
            except Exception as e:
                log.warning("pdf_extraction_failed", filename=filename, error=str(e))
                return content.decode("utf-8", errors="ignore"), meta

        if file_type == "docx":
            try:
                from docx import Document as DocxDocument  # type: ignore[reportMissingImports]
                doc = DocxDocument(io.BytesIO(content))
                paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
                meta["paragraph_count"] = len(paragraphs)
                return "\n\n".join(paragraphs), meta
            except Exception as e:
                log.warning("docx_extraction_failed", filename=filename, error=str(e))
                return content.decode("utf-8", errors="ignore"), meta

        if file_type == "html":
            try:
                from bs4 import BeautifulSoup  # type: ignore[reportMissingImports]
                soup = BeautifulSoup(content, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                extracted = soup.get_text(separator="\n", strip=True)
                return extracted, meta
            except Exception as e:
                log.warning("html_extraction_failed", filename=filename, error=str(e))
                return content.decode("utf-8", errors="ignore"), meta

        return content.decode("utf-8", errors="ignore"), meta

    @staticmethod
    def _classify_document(text: str, filename: str) -> dict:
        text_lower = text.lower()

        doc_type = "other"
        if any(kw in text_lower for kw in ["act ", "section ", "statute", "legislation", "regulation"]):
            doc_type = "statute"
        elif any(kw in text_lower for kw in ["court", "judgment", "appeal", "plaintiff", "defendant", "held that"]):
            doc_type = "judgment"
        elif any(kw in text_lower for kw in ["agreement", "contract", "party of the first part", "whereas"]):
            doc_type = "contract"
        elif any(kw in text_lower for kw in ["memo", "memorandum", "legal opinion", "advice"]):
            doc_type = "memo"
        elif "filing" in text_lower or "affidavit" in text_lower:
            doc_type = "filing"

        jurisdiction = "MY"
        if any(kw in text_lower for kw in ["singapore", "sg ", "sgc", "singapore high court"]):
            jurisdiction = "SG"
        elif any(kw in text_lower for kw in ["hong kong", "hk ", "hkcfa", "hong kong court"]):
            jurisdiction = "HK"
        elif any(kw in text_lower for kw in ["china", "prc ", "supreme people's court"]):
            jurisdiction = "CN"
        elif any(kw in text_lower for kw in ["indonesia", "id ", "mahkamah agung"]):
            jurisdiction = "ID"

        language = "en"
        ascii_ratio = sum(1 for c in text[:1000] if ord(c) < 128) / max(1, len(text[:1000]))
        if ascii_ratio < 0.7:
            language = "en"

        privilege = "confidential"

        legal_system = "common_law"
        if jurisdiction in ("CN", "ID", "VN"):
            legal_system = "civil_law"
        elif jurisdiction == "MY":
            legal_system = "mixed"

        return {
            "doc_type": doc_type,
            "jurisdiction": jurisdiction,
            "language": language,
            "privilege": privilege,
            "legal_system": legal_system,
        }

    @staticmethod
    def _chunk_text(text: str, max_chars: int | None = None, overlap: int | None = None) -> list[dict]:
        _max_chars: int = max_chars if max_chars is not None else DocumentService.MAX_CHUNK_CHARS
        _overlap: int = overlap if overlap is not None else DocumentService.CHUNK_OVERLAP_CHARS

        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        chunks = []
        current_chunk = ""
        current_para_idx = 0

        for i, para in enumerate(paragraphs):
            if len(current_chunk) + len(para) + 2 > _max_chars and current_chunk:
                chunks.append({
                    "content": current_chunk.strip(),
                    "paragraph_start": current_para_idx,
                    "paragraph_end": i - 1,
                })
                overlap_text = current_chunk[-_overlap:] if len(current_chunk) > _overlap else current_chunk
                current_chunk = overlap_text + "\n\n" + para
                current_para_idx = i
            else:
                if current_chunk:
                    current_chunk += "\n\n"
                current_chunk += para

        if current_chunk:
            chunks.append({
                "content": current_chunk.strip(),
                "paragraph_start": current_para_idx,
                "paragraph_end": len(paragraphs) - 1,
            })

        return chunks

    @classmethod
    async def ingest(
        cls,
        session: AsyncSession,
        user: dict,
        matter_id: UUID,
        file: UploadFile,
        *,
        doc_type: str | None = None,
        jurisdiction: str | None = None,
        language: str | None = None,
        privilege: str | None = None,
        legal_system: str | None = None,
        source_id: str | None = None,
    ) -> DocumentRecord:
        settings = get_settings()
        filename = file.filename or "upload.bin"
        ext = Path(filename).suffix.lower()
        ct = (file.content_type or "").lower()
        if ext and ext not in cls.ALLOWED_EXTENSIONS:
            raise DocumentIngestionError(f"Unsupported file type: {ext}")
        if ct and ct not in cls.ALLOWED_CONTENT_TYPES and not ct.startswith("text/"):
            # Allow unknown browser content types when extension is explicitly allowed.
            if ext not in cls.ALLOWED_EXTENSIONS:
                raise DocumentIngestionError(f"Unsupported content type: {ct}")

        content = await file.read()
        if not content:
            raise DocumentIngestionError("Uploaded file is empty")
        if len(content) > cls.MAX_UPLOAD_BYTES:
            raise DocumentIngestionError(f"File too large (max {cls.MAX_UPLOAD_BYTES // (1024 * 1024)} MB)")

        sha = hashlib.sha256(content).hexdigest()

        # Idempotency: check if document with same hash already exists
        existing = (await session.execute(
            select(DocumentRecord).where(DocumentRecord.sha256 == sha, DocumentRecord.matter_id == matter_id)
        )).scalar_one_or_none()
        if existing:
            log.info("document_already_ingested", matter_id=str(matter_id), doc_id=existing.id, sha256=sha)
            return existing

        base = Path(settings.storage_local_path) / str(matter_id)
        base.mkdir(parents=True, exist_ok=True)
        safe_name = Path(filename).name.replace('/', '_').replace('\\', '_')
        target = base / f"{sha}_{safe_name}"
        target.write_bytes(content)

        file_type, extract_method = cls._detect_file_type(safe_name, file.content_type)
        extracted_text, extraction_meta = cls._extract_text(content, file_type, safe_name)

        if not extracted_text.strip():
            raise DocumentIngestionError("No text content extracted from document")

        classification = cls._classify_document(extracted_text, file.filename or "")

        final_doc_type = doc_type or classification["doc_type"]
        final_jurisdiction = jurisdiction or classification["jurisdiction"]
        final_language = language or classification["language"]
        final_privilege = privilege or classification["privilege"]
        final_legal_system = legal_system or classification["legal_system"]

        chunks = cls._chunk_text(extracted_text)

        async def _do_ingest() -> DocumentRecord:
            await session.execute(
                sql_text("SELECT set_config('app.matter_id', :mid, true)"),
                {"mid": str(matter_id)},
            )

            final_source_id = source_id or f"upload:{sha}"
            res = await session.execute(
                sql_text("""
                    INSERT INTO legal_platform.legal_document
                      (matter_id, doc_type, jurisdiction, legal_system, language, in_force, privilege, source_id, title, body, meta)
                    VALUES
                      (:matter_id, :doc_type, :jurisdiction, :legal_system, :language, true, :privilege, :source_id, :title, :body, :meta)
                    ON CONFLICT (matter_id, source_id) DO UPDATE SET
                      body = EXCLUDED.body,
                      title = EXCLUDED.title,
                      meta = EXCLUDED.meta,
                      updated_at = now()
                    RETURNING id
                """),
                {
                    "matter_id": str(matter_id),
                    "doc_type": final_doc_type,
                    "jurisdiction": final_jurisdiction,
                    "legal_system": final_legal_system,
                    "language": final_language,
                    "privilege": final_privilege,
                    "source_id": final_source_id,
                    "title": file.filename or "upload.bin",
                    "body": extracted_text[:cls.MAX_BODY_CHARS],
                    "meta": json.dumps({
                        "uploaded_by": str(user.get("id")),
                        "extraction": extraction_meta,
                        "classification": classification,
                        "chunk_count": len(chunks),
                        "status": "chunked",
                    }),
                },
            )
            legal_document_id = res.scalar_one()

            for idx, chunk in enumerate(chunks):
                await session.execute(
                    sql_text("""
                        INSERT INTO legal_platform.legal_chunk
                          (document_id, matter_id, jurisdiction, legal_system, language, in_force, privilege,
                           chunk_index, paragraph_ref, content, meta)
                        VALUES
                          (:document_id, :matter_id, :jurisdiction, :legal_system, :language, true, :privilege,
                           :chunk_index, :paragraph_ref, :content, :meta)
                    """),
                    {
                        "document_id": legal_document_id,
                        "matter_id": str(matter_id),
                        "jurisdiction": final_jurisdiction,
                        "legal_system": final_legal_system,
                        "language": final_language,
                        "privilege": final_privilege,
                        "chunk_index": idx,
                        "paragraph_ref": f"{chunk['paragraph_start']}-{chunk['paragraph_end']}",
                        "content": chunk["content"],
                        "meta": json.dumps({
                            "extraction_method": extract_method,
                            "paragraph_range": f"{chunk['paragraph_start']}-{chunk['paragraph_end']}",
                        }),
                    },
                )

            rec = DocumentRecord(
                matter_id=matter_id,
                storage_uri=str(target),
                sha256=sha,
                filename=file.filename or "upload.bin",
                content_type=file.content_type,
                doc_type=final_doc_type,
                jurisdiction=final_jurisdiction,
                language=final_language,
                privilege=final_privilege,
                in_force=True,
                source_id=final_source_id,
                legal_document_id=legal_document_id,
                meta={
                    "uploaded_by": str(user.get("id")),
                    "extraction": extraction_meta,
                    "classification": classification,
                    "chunk_count": len(chunks),
                    "status": "chunked",
                },
            )
            session.add(rec)

            await session.flush()
            await session.refresh(rec)
            return rec

        if session.in_transaction():
            rec = await _do_ingest()
            await session.commit()
        else:
            async with session.begin():
                rec = await _do_ingest()
            # begin() commits on exit

        # Best-effort embedding generation; ingestion succeeds even when embeddings unavailable.
        # This is a local smoke/E2E path: keep bounded so upload API remains responsive.
        try:
            import asyncio

            from app.services.embeddings import get_embedding_service

            async def _embed() -> dict[str, Any]:
                emb = await get_embedding_service(session)
                return await emb.embed_document_chunks(
                    matter_id=str(matter_id),
                    legal_document_id=int(rec.legal_document_id),
                )

            embed_result = await asyncio.wait_for(_embed(), timeout=8.0)
            rec.meta = {**(rec.meta or {}), "embedding": embed_result}
            session.add(rec)
            await session.commit()
            await session.refresh(rec)
        except Exception as exc:
            log.warning("document_embedding_failed", matter_id=str(matter_id), doc_id=str(rec.id), error=str(exc))
            try:
                await session.rollback()
            except Exception:
                pass

        log.info("document_ingested", matter_id=str(matter_id), doc_id=rec.id, legal_doc_id=rec.legal_document_id, chunks=len(chunks))
        return rec

    @staticmethod
    async def get(session: AsyncSession, doc_id: UUID) -> DocumentRecord | None:
        return (await session.execute(select(DocumentRecord).where(DocumentRecord.id == doc_id))).scalar_one_or_none()

    @staticmethod
    def _status_payload(rec: DocumentRecord, *, chunk_count: int = 0, has_embeddings: bool = False, error: str | None = None) -> dict[str, Any]:
        meta = rec.meta or {}
        err = error or meta.get("error")
        status = str(meta.get("status") or "uploaded")
        if err:
            status = "failed"
        elif chunk_count > 0 and has_embeddings:
            status = "completed"
        elif chunk_count > 0:
            status = "processing"
        elif status in {"stored", "chunked"}:
            status = "processing"
        elif status not in {"uploaded", "queued", "processing", "completed", "failed", "cancelled"}:
            status = "uploaded"

        progress = 10
        if status == "queued":
            progress = 15
        elif status == "processing":
            progress = 75 if chunk_count > 0 else 40
        elif status == "completed":
            progress = 100
        elif status == "failed":
            progress = 100

        return {
            "id": str(rec.id),
            "document_id": str(rec.id),
            "matter_id": str(rec.matter_id),
            "matterId": str(rec.matter_id),
            "filename": rec.filename,
            "status": status,
            "progress": progress,
            "error": err,
            "chunk_count": chunk_count,
            "has_embeddings": has_embeddings,
            "legal_document_id": rec.legal_document_id,
            "doc_type": rec.doc_type,
            "content_type": rec.content_type,
            "created_at": rec.created_at.isoformat() if rec.created_at else None,
            "updated_at": rec.created_at.isoformat() if rec.created_at else None,
            "createdAt": rec.created_at.isoformat() if rec.created_at else None,
            "updatedAt": rec.created_at.isoformat() if rec.created_at else None,
            "meta": meta,
        }

    @staticmethod
    async def get_ingestion_status(session: AsyncSession, *, matter_id: UUID, doc_id: UUID, persist: bool = True) -> dict[str, Any] | None:
        rec = await DocumentService.get(session, doc_id)
        if rec is None or rec.matter_id != matter_id:
            return None
        chunk_count = 0
        has_embeddings = False
        if rec.legal_document_id is not None:
            row = (
                await session.execute(
                    sql_text(
                        """
                        SELECT
                          count(*)::int AS chunk_count,
                          count(*) FILTER (WHERE embedding IS NOT NULL)::int AS embedded_count
                        FROM legal_platform.legal_chunk
                        WHERE matter_id = CAST(:mid AS uuid) AND document_id = :doc_id
                        """
                    ),
                    {"mid": str(matter_id), "doc_id": int(rec.legal_document_id)},
                )
            ).mappings().first()
            if row:
                chunk_count = int(row.get("chunk_count") or 0)
                has_embeddings = int(row.get("embedded_count") or 0) > 0
        payload = DocumentService._status_payload(rec, chunk_count=chunk_count, has_embeddings=has_embeddings)
        # Persist computed status for list views (best-effort; no transaction breakage).
        if persist:
            try:
                desired = payload["status"]
                if (rec.meta or {}).get("status") != desired:
                    rec.meta = {**(rec.meta or {}), "status": desired, "chunk_count": chunk_count, "has_embeddings": has_embeddings}
                    session.add(rec)
                    await session.commit()
                    await session.refresh(rec)
            except Exception:
                try:
                    await session.rollback()
                except Exception:
                    pass
        return payload

    @staticmethod
    async def delete(session: AsyncSession, *, matter_id: UUID, doc_id: UUID, user: dict | None = None) -> bool:
        rec = await DocumentService.get(session, doc_id)
        if rec is None or rec.matter_id != matter_id:
            return False
        async def _do_delete() -> None:
            await session.execute(sql_text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            if rec.legal_document_id is not None:
                await session.execute(
                    sql_text("DELETE FROM legal_platform.legal_chunk WHERE matter_id = CAST(:mid AS uuid) AND document_id = :doc_id"),
                    {"mid": str(matter_id), "doc_id": int(rec.legal_document_id)},
                )
                await session.execute(
                    sql_text("DELETE FROM legal_platform.legal_document WHERE matter_id = CAST(:mid AS uuid) AND id = :doc_id"),
                    {"mid": str(matter_id), "doc_id": int(rec.legal_document_id)},
                )
            await session.execute(
                sql_text("DELETE FROM legal_platform.document_records WHERE id = CAST(:id AS uuid) AND matter_id = CAST(:mid AS uuid)"),
                {"id": str(rec.id), "mid": str(matter_id)},
            )

        if session.in_transaction():
            await _do_delete()
            await session.commit()
        else:
            async with session.begin():
                await _do_delete()
        try:
            p = Path(rec.storage_uri)
            if p.exists() and p.is_file():
                p.unlink()
        except Exception as exc:
            log.warning("document_file_delete_failed", doc_id=str(doc_id), error=str(exc))
        log.info("document_deleted", matter_id=str(matter_id), doc_id=str(doc_id), by=str((user or {}).get("id")))
        return True

    @staticmethod
    async def get_by_legal_doc_id(session: AsyncSession, legal_doc_id: int) -> DocumentRecord | None:
        return (await session.execute(select(DocumentRecord).where(DocumentRecord.legal_document_id == legal_doc_id))).scalar_one_or_none()

    @staticmethod
    async def list_by_matter(session: AsyncSession, matter_id: UUID, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        rows = list((await session.execute(
            select(DocumentRecord)
            .where(DocumentRecord.matter_id == matter_id)
            .order_by(DocumentRecord.created_at.desc())
            .limit(limit)
            .offset(offset)
        )).scalars().all())
        items: list[dict[str, Any]] = []
        for rec in rows:
            # Compute status from stored metadata/chunks when available.
            try:
                status_obj = await DocumentService.get_ingestion_status(session, matter_id=matter_id, doc_id=rec.id, persist=False)
            except Exception:
                status_obj = DocumentService._status_payload(rec)
            meta = rec.meta or {}
            items.append({
                "id": str(rec.id),
                "matter_id": str(rec.matter_id),
                "matterId": str(rec.matter_id),
                "filename": rec.filename,
                "title": rec.filename,
                "content_type": rec.content_type,
                "sha256": rec.sha256,
                "doc_type": rec.doc_type,
                "docType": rec.doc_type,
                "jurisdiction": rec.jurisdiction,
                "language": rec.language,
                "privilege": rec.privilege,
                "in_force": rec.in_force,
                "legal_document_id": rec.legal_document_id,
                "created_at": rec.created_at.isoformat() if rec.created_at else None,
                "updated_at": rec.created_at.isoformat() if rec.created_at else None,
                "createdAt": rec.created_at.isoformat() if rec.created_at else None,
                "updatedAt": rec.created_at.isoformat() if rec.created_at else None,
                "status": (status_obj or {}).get("status", meta.get("status", "uploaded")),
                "progress": (status_obj or {}).get("progress", 0),
                "error": (status_obj or {}).get("error"),
                "chunk_count": (status_obj or {}).get("chunk_count", 0),
                "has_embeddings": (status_obj or {}).get("has_embeddings", False),
                "meta": meta,
            })
        return items

    @staticmethod
    async def reprocess(session: AsyncSession, doc_id: UUID) -> DocumentRecord:
        rec = await DocumentService.get(session, doc_id)
        if not rec:
            raise DocumentIngestionError(f"Document {doc_id} not found")
        raise NotImplementedError("Reprocess requires file re-upload or storage access")