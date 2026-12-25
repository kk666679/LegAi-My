from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import Any

import httpx
import pdfplumber  # type: ignore[reportMissingImports]
from bs4 import BeautifulSoup  # type: ignore[reportMissingImports]

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)
settings = get_settings()


@dataclass
class ScrapedAct:
    act_number: int
    title: str
    source_url: str
    pdf_url: str | None = None
    full_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class LOMScraper:
    """Scraper for Law of Malaysia (lom.agc.gov.my)."""

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or settings.lom_base_url).rstrip("/")
        self.client = httpx.AsyncClient(timeout=60, follow_redirects=True)

    async def fetch_acts_list(self) -> list[dict[str, Any]]:
        """Fetch list of Acts from LOM. Returns list of {act_number, title, url}."""
        try:
            resp = await self.client.get(settings.lom_acts_list_url)
            resp.raise_for_status()
        except Exception as exc:
            log.warning("lom_fetch_failed", url=settings.lom_acts_list_url, error=str(exc))
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        acts = []
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True)
            href_attr = link.get("href", "")
            href = href_attr if isinstance(href_attr, str) else str(href_attr)
            m = re.search(r"Act\s*(\d+)", text, re.IGNORECASE)
            if m and ("act" in text.lower() or "akta" in text.lower()):
                acts.append({
                    "act_number": int(m.group(1)),
                    "title": text,
                    "url": href if href.startswith("http") else f"{self.base_url}{href}",
                })
        return acts

    async def fetch_act_pdf_text(self, pdf_url: str) -> str:
        """Download a PDF and extract text using pdfplumber."""
        try:
            resp = await self.client.get(pdf_url)
            resp.raise_for_status()
        except Exception as exc:
            log.warning("pdf_download_failed", url=pdf_url, error=str(exc))
            return ""

        text_parts = []
        try:
            with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
        except Exception as exc:
            log.warning("pdf_parse_failed", url=pdf_url, error=str(exc))
        return "\n\n".join(text_parts)

    async def scrape_act(self, act_number: int, title: str, source_url: str, pdf_url: str | None = None) -> ScrapedAct:
        full_text = ""
        if pdf_url:
            full_text = await self.fetch_act_pdf_text(pdf_url)
        if not full_text:
            try:
                resp = await self.client.get(source_url)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                full_text = soup.get_text(separator="\n", strip=True)
            except Exception as exc:
                log.warning("act_page_fetch_failed", url=source_url, error=str(exc))

        return ScrapedAct(
            act_number=act_number,
            title=title,
            source_url=source_url,
            pdf_url=pdf_url,
            full_text=full_text or f"[No text extracted for Act {act_number}]",
        )

    async def close(self):
        await self.client.aclose()
