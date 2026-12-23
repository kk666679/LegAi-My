from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class LegalRecordProvenance(Base):
    """Time-aware legal record provenance (metadata-first; content may be unverified)."""

    __tablename__ = "legal_record_provenance"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    record_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)  # e.g. lom-act-889
    act_no: Mapped[int | None] = mapped_column(BigInteger, index=True)
    title_en: Mapped[str | None] = mapped_column(Text)
    title_ms: Mapped[str | None] = mapped_column(Text)
    jurisdiction: Mapped[str] = mapped_column(String(32), nullable=False, default="Malaysia")
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="LOM_AGC")
    source_url: Mapped[str | None] = mapped_column(Text)

    # Source timeline (legal authority)
    royal_assent_at: Mapped[str | None] = mapped_column(String(32))
    published_at: Mapped[str | None] = mapped_column(String(32))
    commenced_at: Mapped[str | None] = mapped_column(String(32))
    effective_status: Mapped[str] = mapped_column(String(32), nullable=False, default="status_unverified")
    amendment_history: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    revision_version: Mapped[str | None] = mapped_column(String(128))
    commencement_remark: Mapped[str | None] = mapped_column(Text)
    territorial_scope: Mapped[str | None] = mapped_column(Text)

    # System timeline (LawMate provenance)
    retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_snapshot_id: Mapped[str | None] = mapped_column(String(128), index=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[str | None] = mapped_column(String(255))
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    embedding_model: Mapped[str | None] = mapped_column(String(255))
    content_hash: Mapped[str | None] = mapped_column(String(128), index=True)

    # Verification
    source_verified: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    content_verified: Mapped[str] = mapped_column(String(32), nullable=False, default="metadata_only")
    status_verified: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    verification_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    verification_evidence: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    domains: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LegalChunkProvenance(Base):
    """Chunk-level provenance; inherits source timeline, owns content hash/indexing."""

    __tablename__ = "legal_chunk_provenance"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chunk_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    record_key: Mapped[str] = mapped_column(String(128), ForeignKey("legal_platform.legal_record_provenance.record_key", ondelete="CASCADE"), nullable=False, index=True)
    act_no: Mapped[int | None] = mapped_column(BigInteger, index=True)
    section: Mapped[str | None] = mapped_column(String(128))
    subsection: Mapped[str | None] = mapped_column(String(128))
    revision_version: Mapped[str | None] = mapped_column(String(128))

    # Source timeline snapshot inherited at chunk creation
    source_timeline: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # System timeline for this chunk
    retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_snapshot_id: Mapped[str | None] = mapped_column(String(128), index=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[str | None] = mapped_column(String(255))
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    embedding_model: Mapped[str | None] = mapped_column(String(255))
    content_hash: Mapped[str | None] = mapped_column(String(128), index=True)

    content_verified: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    text: Mapped[str | None] = mapped_column(Text)  # optional: may store reference only in prod
    meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LegalCitationAudit(Base):
    """Audit record for citation gate decisions (no authoritative citation without passing gate)."""

    __tablename__ = "legal_citation_audit"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    citation_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    record_key: Mapped[str | None] = mapped_column(String(128), index=True)
    act_no: Mapped[int | None] = mapped_column(BigInteger, index=True)
    provision: Mapped[str | None] = mapped_column(String(255))
    requested_date: Mapped[str | None] = mapped_column(String(64))
    citation_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reasons: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    effective_status: Mapped[str | None] = mapped_column(String(32))
    source_timeline: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    system_timeline: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    verification: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    actor: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        sa.Index("ix_legal_citation_audit_record_created", "record_key", "created_at"),
    )
