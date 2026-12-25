from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings
from app.services.provider_probe import probe_runtime_providers


def _print_human(result: dict) -> None:
    db = result.get("database", {})
    tgi = result.get("tgi", {})
    small = tgi.get("small", {})
    large = tgi.get("large", {})
    ollama = result.get("ollama", {})
    print("Provider probe")
    print(f"- database: {'ok' if db.get('ok') else 'down'}")
    print(f"- tgi small (bolt): {'ok' if small.get('ok') else 'down'} [{small.get('base_url')}]")
    print(f"- tgi large (super): {'ok' if large.get('ok') else 'down'} [{large.get('base_url')}]")
    print(f"- ollama reachable: {'yes' if ollama.get('reachable') else 'no'} embeddings={'ok' if ollama.get('embeddings_ok') else 'no'}")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Probe DB/TGI/Ollama runtime providers.")
    parser.add_argument("--json", action="store_true", help="Emit JSON only.")
    parser.add_argument("--require-super", action="store_true", help="Exit non-zero if the large/super TGI endpoint is unavailable.")
    parser.add_argument("--require-any-llm", action="store_true", help="Exit non-zero if neither TGI endpoint is available.")
    args = parser.parse_args()

    settings = get_settings()
    result = await probe_runtime_providers(settings)
    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        _print_human(result)
        print(json.dumps(result, indent=2, default=str))

    tgi = result.get("tgi", {})
    small_ok = bool((tgi.get("small") or {}).get("ok"))
    large_ok = bool((tgi.get("large") or {}).get("ok"))
    if args.require_super and not large_ok:
        raise SystemExit(2)
    if args.require_any_llm and not (small_ok or large_ok):
        raise SystemExit(3)


if __name__ == "__main__":
    asyncio.run(main())
