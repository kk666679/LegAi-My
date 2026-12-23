from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings
from app.llm.tokenizer import count_tokens, tokenizer_status


def main() -> None:
    parser = argparse.ArgumentParser(description="Check tokenizer availability for configured models.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    s = get_settings()
    models = [
        ("small/bolt", s.small_model_name),
        ("large/super", s.large_model_name),
    ]
    report = []
    for role, model in models:
        status = tokenizer_status(model)
        status["role"] = role
        sample = "Kontrak ini tertakluk kepada undang-undang Malaysia. PDPA s.7 applies."
        try:
            status["sample_tokens"] = count_tokens(sample, model)
        except Exception as exc:
            status["sample_tokens_error"] = str(exc)
        report.append(status)

    payload = {"ok": any(r.get("ok") for r in report), "models": report}
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        for r in report:
            print(f"- {r['role']}: {'ok' if r.get('ok') else 'fallback/missing'} model={r.get('model_name')} source={r.get('source')}")
        print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
