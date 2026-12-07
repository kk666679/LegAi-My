from __future__ import annotations

import json

from app.core.config import get_settings
from app.llm.tokenizer import count_tokens, tokenizer_status


def main() -> None:
    s = get_settings()
    models = [s.small_model_name, s.large_model_name]
    report = []
    for m in models:
        status = tokenizer_status(m)
        sample = "Kontrak ini tertakluk kepada undang-undang Malaysia. PDPA s.7 applies."
        try:
            status["sample_tokens"] = count_tokens(sample, m)
        except Exception as exc:
            status["sample_tokens_error"] = str(exc)
        report.append(status)
    print(json.dumps({"ok": any(r["ok"] for r in report), "models": report}, indent=2))


if __name__ == "__main__":
    main()
