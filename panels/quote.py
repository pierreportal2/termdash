"""Quote panel backed by ZenQuotes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from terminal_dashboard.services.http import HttpClient


_ZEN_QUOTES_URL = "https://zenquotes.io/api/random"


@dataclass
class Quote:
    """Simple quote container."""

    text: str
    author: Optional[str]


class QuotePanel:
    """Fetches and renders an inspirational quote."""

    title = "Quote"

    def __init__(self, client: Optional[HttpClient] = None) -> None:
        self.client = client or HttpClient()
        self._cache: Optional[Quote] = None

    def fetch(self) -> Quote:
        """Fetch and normalize quote data."""

        response = self.client.get(_ZEN_QUOTES_URL)
        payload = response.data
        if not isinstance(payload, list) or not payload:
            raise RuntimeError("Unexpected ZenQuotes payload")

        entry = payload[0]
        if not isinstance(entry, dict):
            raise RuntimeError("Malformed ZenQuotes response entry")

        text = self._extract_text(entry)
        author = self._extract_author(entry)

        if not text:
            raise RuntimeError("ZenQuotes response lacked quote text")

        quote = Quote(text=text, author=author)
        self._cache = quote
        return quote

    def render(self) -> str:
        """Render the quote, using cached data on error."""

        stale_notice: Optional[str] = None
        try:
            quote = self.fetch()
        except Exception as exc:  # noqa: BLE001 - never raise from render
            quote = self._cache
            stale_notice = f"(stale: {exc})" if quote else None

        if quote is None:
            return "Quote: unavailable"

        lines = ["Quote of the Moment", f'"{quote.text}"']
        if quote.author:
            lines.append(f"- {quote.author}")
        if stale_notice:
            lines.append(stale_notice)
        return "\n".join(lines)

    @staticmethod
    def _extract_text(entry: Dict[str, Any]) -> Optional[str]:
        text = entry.get("q")
        if isinstance(text, str):
            stripped = text.strip()
            if stripped:
                return stripped
        return None

    @staticmethod
    def _extract_author(entry: Dict[str, Any]) -> Optional[str]:
        author = entry.get("a") or entry.get("author")
        if isinstance(author, str):
            stripped = author.strip()
            if stripped:
                return stripped
        return None
