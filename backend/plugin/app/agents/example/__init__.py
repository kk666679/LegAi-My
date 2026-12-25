"""__init__ template."""

from app.agents.example.agent import ExampleAgent
from app.agents.example.prompt import EXAMPLE_SYSTEM_PROMPT, example_user_prompt
from app.agents.example.schema import ExampleInput, ExampleOutput

__all__ = [
    "ExampleAgent",
    "ExampleInput",
    "ExampleOutput",
    "EXAMPLE_SYSTEM_PROMPT",
    "example_user_prompt",
]
