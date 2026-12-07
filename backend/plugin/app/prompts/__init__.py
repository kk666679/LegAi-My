"""Prompt configuration and loading for Legai-My agents."""

from app.prompts.base import BASE_SYSTEM_PROMPT, DEFAULT_AGENT_PROMPT, PLATFORM_NAME, PROMPT_VERSION
from app.prompts.registry import (
    PromptRegistry,
    PromptRenderResult,
    PromptTemplate,
    get_system_prompt,
    prompt_registry,
)

__all__ = [
    "BASE_SYSTEM_PROMPT",
    "DEFAULT_AGENT_PROMPT",
    "PLATFORM_NAME",
    "PROMPT_VERSION",
    "PromptRegistry",
    "PromptRenderResult",
    "PromptTemplate",
    "get_system_prompt",
    "prompt_registry",
]
