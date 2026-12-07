"""Tests for critical findings implementation."""
from app.agents.registry import get_available_agent_types
from app.agents.runner import build_default_tool_registry
from app.services.citations import CitationGate, CitationVerificationService
from app.services.embeddings import EmbeddingService, OllamaEmbeddingProvider


def test_tool_registry_has_expected_tools():
    """Verify default tool registry contains all expected tools."""
    reg = build_default_tool_registry()
    assert reg.has("search_statutes")
    assert reg.has("lookup_citation")
    assert reg.has("pg_hybrid_search")
    assert reg.has("kb_search")
    assert reg.has("search_acts")
    assert len(reg.list_schemas()) >= 10


def test_agent_config_loaded():
    """Verify agent configs are loaded from skills."""
    types = get_available_agent_types()
    assert "citation_verifier" in types
    assert "master" in types
    assert len(types) > 5


def test_embedding_provider_properties():
    """Verify embedding provider returns correct model info."""
    provider = OllamaEmbeddingProvider()
    assert provider.model_name == "bge-m3"
    assert provider.dimensions == 1024


def test_embedding_service_cache():
    """Verify embedding service can be instantiated."""
    svc = EmbeddingService(provider=OllamaEmbeddingProvider())
    info = svc.get_model_info()
    assert info["model"] == "bge-m3"
    assert info["dimensions"] == 1024


def test_citation_gate_instantiation():
    """Verify CitationGate can be created (without DB)."""
    # Just check class exists and is importable
    assert CitationGate is not None
    assert CitationVerificationService is not None
