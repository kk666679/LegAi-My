from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class LegalDocument(Base):
    """pgai legal document table - matter-scoped source document metadata."""

    __tablename__ = "legal_document"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    matter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("legal_platform.matters.id"), index=True, nullable=False)
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False, default="other")
    jurisdiction: Mapped[str] = mapped_column(String(32), nullable=False)
    legal_system: Mapped[str] = mapped_column(String(64), nullable=False, default="common_law")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    court: Mapped[str | None] = mapped_column(String(128))
    decision_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    in_force: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    privilege: Mapped[str] = mapped_column(String(32), nullable=False, default="public")
    source_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    citation: Mapped[str | None] = mapped_column(String(512))
    title: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    search_tsv: Mapped[str] = mapped_column(TSVECTOR, sa.Computed("to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(body,''))", persisted=True))

    chunks: Mapped[list[LegalChunk]] = relationship(back_populates="document", cascade="all, delete-orphan")
    outgoing_edges: Mapped[list[CitationEdge]] = relationship(foreign_keys="CitationEdge.from_doc", back_populates="from_document")
    incoming_edges: Mapped[list[CitationEdge]] = relationship(foreign_keys="CitationEdge.to_doc", back_populates="to_document")

    __table_args__ = (
        UniqueConstraint("matter_id", "source_id", name="legal_document_matter_source_uniq"),
    )


class LegalChunk(Base):
    """pgai legal chunk table - pre-chunked content with inherited matter/jurisdiction/privilege."""

    __tablename__ = "legal_chunk"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("legal_platform.legal_document.id", ondelete="CASCADE"), nullable=False, index=True)
    matter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(32), nullable=False)
    legal_system: Mapped[str] = mapped_column(String(64), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False)
    in_force: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    privilege: Mapped[str] = mapped_column(String(32), nullable=False, default="public")
    chunk_index: Mapped[int] = mapped_column(BigInteger, nullable=False)
    paragraph_ref: Mapped[str | None] = mapped_column(String(64))
    page_ref: Mapped[int | None] = mapped_column(BigInteger)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[str | None] = mapped_column(Text, nullable=True)  # vector(1024) stored as text for ORM compat
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    search_tsv: Mapped[str] = mapped_column(TSVECTOR, sa.Computed("to_tsvector('simple', coalesce(content,''))", persisted=True))

    document: Mapped[LegalDocument] = relationship(back_populates="chunks")

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="legal_chunk_document_chunk_uniq"),
    )


class CitationEdge(Base):
    """Citation graph edges between legal documents."""

    __tablename__ = "citation_edge"

    from_doc: Mapped[int] = mapped_column(BigInteger, ForeignKey("legal_platform.legal_document.id", ondelete="CASCADE"), primary_key=True, nullable=False)
    to_doc: Mapped[int] = mapped_column(BigInteger, ForeignKey("legal_platform.legal_document.id", ondelete="CASCADE"), primary_key=True, nullable=False)
    relation: Mapped[str] = mapped_column(String(32), primary_key=True, nullable=False)
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    from_document: Mapped[LegalDocument] = relationship(foreign_keys=[from_doc], back_populates="outgoing_edges")
    to_document: Mapped[LegalDocument] = relationship(foreign_keys=[to_doc], back_populates="incoming_edges")


class DocumentRecord(Base):
    """Metadata for uploaded/stored documents. Retrieval content lives in pgai-managed/legal tables."""

    __tablename__ = "document_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    matter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("legal_platform.matters.id"), index=True, nullable=False)
    storage_uri: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(128))
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False, default="other")
    jurisdiction: Mapped[str] = mapped_column(String(32), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False)
    privilege: Mapped[str] = mapped_column(String(32), nullable=False, default="confidential")
    in_force: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_id: Mapped[str | None] = mapped_column(String(255), index=True)
    legal_document_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)