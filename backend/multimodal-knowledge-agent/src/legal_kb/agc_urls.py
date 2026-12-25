from __future__ import annotations

"""AGC Laws of Malaysia URL builders.

These are constructed entrypoints. They are NOT proof of a live fetch.
Per-act detail URLs use the AGC tokenized format; the stable act number is embedded.
"""

AGC_PORTAL = "https://lom.agc.gov.my"
AGC_PRINCIPAL_LIST = "https://lom.agc.gov.my/principal-act.php?type=original"
AGC_FEDERAL_CONSTITUTION = "https://lom.agc.gov.my/federal-constitution.php"


def act_detail_url(act_no: int | None) -> str | None:
    """Best-effort AGC act detail entrypoint. Tokenized params vary; act number is stable."""
    if act_no is None:
        return AGC_FEDERAL_CONSTITUTION
    return f"https://lom.agc.gov.my/act-detail.php?act={act_no}"


def act_pdf_url(act_no: int | None) -> str | None:
    if act_no is None:
        return None
    return f"https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20{act_no}.pdf"


def source_snapshot_id(generated_at: str) -> str:
    return f"lom-{generated_at}"
