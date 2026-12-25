from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ORM_POSTGRES_URL_ENV = "ORM_POSTGRES_URL"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_debug: bool = False
    app_secret_key: str = "change-me-in-dev-only"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/postgres"
    database_url_sync: str = "postgresql+psycopg://postgres:postgres@localhost:5432/postgres"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    tgi_small_url: str = Field(
        default="http://localhost:8081/v1",
        validation_alias=AliasChoices("TGI_SMALL_URL", "TGI_BOLT_URL"),
    )
    tgi_large_url: str = Field(
        default="http://localhost:8082/v1",
        validation_alias=AliasChoices("TGI_LARGE_URL", "TGI_SUPER_URL"),
    )
    tgi_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("TGI_API_KEY", "LLM_API_KEY"),
    )
    small_model_name: str = Field(
        default="nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB",
        validation_alias=AliasChoices("SMALL_MODEL_NAME", "TGI_BOLT_MODEL"),
    )
    large_model_name: str = Field(
        default="nvidia/NVIDIA-Nemotron-3-Super-120B-A12B",
        validation_alias=AliasChoices("LARGE_MODEL_NAME", "TGI_SUPER_MODEL"),
    )

    tokenizer_small_name: str = Field(
        default="",
        validation_alias=AliasChoices("TOKENIZER_SMALL_NAME", "TOKENIZER_BOLT_NAME"),
    )
    tokenizer_large_name: str = Field(
        default="",
        validation_alias=AliasChoices("TOKENIZER_LARGE_NAME", "TOKENIZER_SUPER_NAME"),
    )
    tokenizer_trust_remote_code: bool = Field(default=False, validation_alias=AliasChoices("TOKENIZER_TRUST_REMOTE_CODE", "HF_TRUST_REMOTE_CODE"))
    tokenizer_local_files_only: bool = Field(default=False, validation_alias=AliasChoices("TOKENIZER_LOCAL_FILES_ONLY", "HF_LOCAL_FILES_ONLY"))
    tokenizer_cache_dir: str = ".data/tokenizers"
    tokenizer_revision: str | None = Field(default=None, validation_alias=AliasChoices("TOKENIZER_REVISION", "HF_REVISION"))

    retrieval_backend: Literal["pg"] = "pg"
    embedding_model: str = Field(
        default="bge-m3",
        validation_alias=AliasChoices("EMBEDDING_MODEL", "OLLAMA_EMBEDDING_MODEL"),
    )
    embedding_dimensions: int = 1024
    ollama_host: str = Field(
        default="http://localhost:11434",
        validation_alias=AliasChoices("OLLAMA_HOST", "OLLAMA_BASE_URL"),
    )
    ollama_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("OLLAMA_API_KEY", "OLLAMA_CLOUD_API_KEY"),
    )

    # LOM (Law of Malaysia) scraper config
    lom_base_url: str = "https://lom.agc.gov.my"
    lom_acts_list_url: str = "https://lom.agc.gov.my/acts-list"

    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    storage_backend: Literal["local", "s3", "azure", "gcs"] = "local"
    storage_local_path: str = "./.data/storage"

    log_level: str = "INFO"
    metrics_enabled: bool = True

    agent_max_steps: int = 30
    agent_escalate_severity: str = "medium"

    # Development-only auth fallback. Must remain False in production.
    allow_dev_login: bool = False

    # ORM alias from .env.local (Prisma format)
    orm_postgres_url: str | None = None

    # Additive coexistence schema for live Prisma DB. Empty = default/public.
    db_schema: str = "legal_platform"

    # Integrations
    integration_encryption_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("INTEGRATION_ENCRYPTION_KEY", "ENCRYPTION_KEY"),
    )
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None
    microsoft_client_id: str | None = None
    microsoft_client_secret: str | None = None
    microsoft_redirect_uri: str | None = None
    microsoft_tenant_id: str = "common"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    frontend_base_url: str = Field(default="http://localhost:3000", validation_alias=AliasChoices("FRONTEND_BASE_URL", "NEXT_PUBLIC_APP_URL", "APP_URL"))
    backend_public_url: str = Field(default="http://localhost:8000", validation_alias=AliasChoices("BACKEND_PUBLIC_URL", "PUBLIC_BACKEND_URL"))

    @field_validator("retrieval_backend")
    @classmethod
    def _pg_only(cls, v: str) -> str:
        if v != "pg":
            raise ValueError("retrieval_backend must be 'pg'; Qdrant has been removed")
        return v

    def model_post_init(self, __context: object) -> None:
        import os

        # Prefer explicit BOLT/SUPER env names when present (common in .env.local).
        def _pick(*keys: str) -> str | None:
            for k in keys:
                v = os.getenv(k)
                if v and v.strip():
                    return v.strip()
            return None

        bolt_url = _pick("TGI_BOLT_URL")
        super_url = _pick("TGI_SUPER_URL")
        def _norm_tgi(u: str) -> str:
            u = u.rstrip("/")
            return u if u.endswith("/v1") else f"{u}/v1"
        if bolt_url:
            object.__setattr__(self, "tgi_small_url", _norm_tgi(bolt_url))
        if super_url:
            object.__setattr__(self, "tgi_large_url", _norm_tgi(super_url))
        bolt_model = _pick("TGI_BOLT_MODEL")
        super_model = _pick("TGI_SUPER_MODEL")
        if bolt_model:
            object.__setattr__(self, "small_model_name", bolt_model)
        if super_model:
            object.__setattr__(self, "large_model_name", super_model)
        emb_model = _pick("OLLAMA_EMBEDDING_MODEL")
        if emb_model:
            object.__setattr__(self, "embedding_model", emb_model)
        ollama_host = _pick("OLLAMA_HOST", "OLLAMA_BASE_URL")
        if ollama_host:
            object.__setattr__(self, "ollama_host", ollama_host.rstrip("/"))

        # Resolve from .env.local ORM alias if present
        raw = (
            self.orm_postgres_url
            or os.getenv("ORM_POSTGRES_URL")
            or os.getenv("ORM_PRISMA_DATABASE_URL")
            or os.getenv("DATABASE_URL")
        )
        if raw:
            url = raw
            if url.startswith("postgres://"):
                url = url.replace("postgres://", "postgresql+psycopg://", 1)
            elif url.startswith("postgresql://"):
                url = url.replace("postgresql://", "postgresql+psycopg://", 1)
            # Ensure asyncpg for async URL
            async_url = url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1)
            # asyncpg uses ssl= not sslmode=
            async_url = async_url.replace("sslmode=require", "ssl=require")
            object.__setattr__(self, "database_url", async_url)
            object.__setattr__(self, "database_url_sync", url)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
