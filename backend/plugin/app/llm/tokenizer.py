from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.logging import get_logger

log = get_logger(__name__)


def _cache_dir() -> str | None:
    try:
        from app.core.config import get_settings

        value = (get_settings().tokenizer_cache_dir or "").strip()
    except Exception:
        value = ".data/tokenizers"
    if not value:
        return None
    path = Path(value)
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def resolve_tokenizer_name(model_name: str) -> str:
    """Resolve logical model name to configured tokenizer/HF repo name."""
    raw = (model_name or "").strip()
    if not raw:
        return raw
    try:
        from app.core.config import get_settings

        s = get_settings()
        mapping = {
            (s.small_model_name or "").strip(): (s.tokenizer_small_name or "").strip(),
            (s.large_model_name or "").strip(): (s.tokenizer_large_name or "").strip(),
            "small": (s.tokenizer_small_name or s.small_model_name or "").strip(),
            "large": (s.tokenizer_large_name or s.large_model_name or "").strip(),
        }
        return mapping.get(raw) or raw
    except Exception:
        return raw


@lru_cache(maxsize=8)
def _get_hf_tokenizer(model_name: str) -> Any | None:
    resolved = resolve_tokenizer_name(model_name)
    try:
        from transformers import AutoTokenizer  # type: ignore

        from app.core.config import get_settings

        s = get_settings()
        kwargs: dict[str, Any] = {
            "trust_remote_code": bool(s.tokenizer_trust_remote_code),
            "local_files_only": bool(s.tokenizer_local_files_only),
        }
        cache_dir = _cache_dir()
        if cache_dir:
            kwargs["cache_dir"] = cache_dir
        if s.tokenizer_revision:
            kwargs["revision"] = s.tokenizer_revision
        # tokenizers/sentencepiece-backed repos both load through AutoTokenizer.
        return AutoTokenizer.from_pretrained(resolved, **kwargs)
    except Exception as exc:  # pragma: no cover - environment dependent
        log.warning("tokenizer_load_failed", model=model_name, resolved=resolved, error=str(exc))
        return None


def tokenizer_status(model_name: str) -> dict[str, Any]:
    resolved = resolve_tokenizer_name(model_name)
    tok = _get_hf_tokenizer(model_name)
    return {
        "ok": tok is not None,
        "model": model_name,
        "resolved": resolved,
        "cache_dir": _cache_dir(),
        "tokenizer_class": type(tok).__name__ if tok is not None else None,
    }


def count_tokens(text: str, model_name: str) -> int:
    """Token accounting for model-aware budgeting; fallback is a conservative estimate."""
    if not text:
        return 0
    tok = _get_hf_tokenizer(model_name)
    if tok is not None:
        try:
            return int(len(tok.encode(text)))
        except Exception as exc:
            log.debug("tokenizer_encode_failed", model=model_name, error=str(exc))
    # Conservative fallback when tokenizer unavailable.
    return max(1, (len(text) + 3) // 4)


def truncate_to_token_limit(text: str, model_name: str, max_tokens: int) -> str:
    """Best-effort truncation to a token budget. Returns original text when within budget."""
    limit = max(0, int(max_tokens))
    if limit == 0 or not text:
        return ""
    if count_tokens(text, model_name) <= limit:
        return text
    tok = _get_hf_tokenizer(model_name)
    if tok is not None:
        try:
            ids = tok.encode(text)
            if len(ids) <= limit:
                return text
            return tok.decode(ids[:limit], skip_special_tokens=True)
        except Exception as exc:
            log.debug("tokenizer_truncate_failed", model=model_name, error=str(exc))
    # Fallback: approximate 4 chars/token.
    return text[: limit * 4]
