"""Headlines panel powered by Hacker News front-page search."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from terminal_dashboard.services.http import HttpClient


_HN_URL = "https://hn.algolia.com/api/v1/search"


@dataclass
class Headline:
    """Slim representation of a Hacker News story."""

    title: str
    url: Optional[str]
    points: Optional[int]
    author: Optional[str]
    comments: Optional[int]


class HeadlinesPanel:
    """Fetches and renders top news headlines from Hacker News."""

    title = "Headlines"

    def __init__(self, max_items: int = 5, client: Optional[HttpClient] = None) -> None:
        self.max_items = max(1, max_items)
        self.client = client or HttpClient()
        self._cache: List[Headline] = []

    def fetch(self) -> List[Headline]:
        """Fetch and normalize headline data."""

        params = {
            "tags": "front_page",
            "hitsPerPage": self.max_items,
        }
        response = self.client.get(_HN_URL, params=params)
        payload = response.data
        if not isinstance(payload, dict):
            raise RuntimeError("Unexpected response payload from Hacker News API")

        hits = payload.get("hits", [])
        if not isinstance(hits, list):
            raise RuntimeError("Malformed Hacker News API response: expected list of hits")

        headlines = []
        for hit in hits[: self.max_items]:
            if not isinstance(hit, dict):
                continue
            headlines.append(
                Headline(
                    title=str(hit.get("title") or hit.get("story_title") or "(untitled)"),
                    url=self._maybe_str(hit.get("url") or hit.get("story_url")),
                    points=self._maybe_int(hit.get("points")),
                    author=self._maybe_str(hit.get("author")),
                    comments=self._maybe_int(hit.get("num_comments")),
                )
            )

        if not headlines:
            raise RuntimeError("Hacker News API returned no usable headlines")

        self._cache = headlines
        return headlines

    def render(self) -> str:
        """Render the headline list, falling back to cached content on error."""

        stale_notice: Optional[str] = None
        try:
            headlines = self.fetch()
        except Exception as exc:  # noqa: BLE001 - rendering should not propagate exceptions
            headlines = self._cache
            stale_notice = f"(stale: {exc})" if headlines else None

        if not headlines:
            return "Headlines: unavailable"

        lines = ["Top Headlines"]
        for idx, headline in enumerate(headlines, 1):
            title_line = f"{idx}. {headline.title}"
            lines.append(title_line)

            metadata_parts: List[str] = []
            host = self._host_from_url(headline.url)
            if host:
                metadata_parts.append(host)
            stats_parts = self._format_stats(headline)
            if stats_parts:
                metadata_parts.append(stats_parts)
            if metadata_parts:
                lines.append(f"   {' • '.join(metadata_parts)}")

        if stale_notice:
            lines.append(stale_notice)

        return "\n".join(lines)

    @staticmethod
    def _maybe_str(value: Any) -> Optional[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped:
                return stripped
        return None

    @staticmethod
    def _maybe_int(value: Any) -> Optional[int]:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _host_from_url(url: Optional[str]) -> Optional[str]:
        if not url:
            return None
        parsed = urlparse(url)
        return parsed.netloc or None

    @staticmethod
    def _format_stats(headline: Headline) -> str:
        parts: List[str] = []
        if headline.points is not None:
            parts.append(f"{headline.points} pts")
        if headline.comments is not None:
            parts.append(f"{headline.comments} comments")
        if headline.author:
            parts.append(f"by {headline.author}")
        return " | ".join(parts)
