"""HTTP helper with lightweight retry/backoff support."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests
from requests import Response
from requests.exceptions import RequestException


LOGGER = logging.getLogger(__name__)


@dataclass
class HttpResponse:
    """Container for normalized HTTP responses."""

    status_code: int
    data: Any
    headers: Dict[str, str]


class HttpClient:
    """Simple HTTP client that retries transient failures."""

    def __init__(
        self,
        timeout: float = 5.0,
        retries: int = 2,
        backoff_factor: float = 0.3,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.timeout = timeout
        self.retries = retries
        self.backoff_factor = backoff_factor
        self._session = session or requests.Session()

    def get(self, url: str, *, params: Optional[Dict[str, Any]] = None) -> HttpResponse:
        """Perform a GET request with retry/backoff semantics."""

        last_error: Optional[Exception] = None
        attempt_count = self.retries + 1
        for attempt in range(attempt_count):
            try:
                response = self._session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                return self._build_response(response)
            except RequestException as exc:  # network errors, timeouts, HTTP 4xx/5xx via raise_for_status
                last_error = exc
                LOGGER.warning(
                    "HTTP GET failed (attempt %s/%s) for %s: %s",
                    attempt + 1,
                    attempt_count,
                    url,
                    exc,
                )
                if attempt >= self.retries:
                    break
                sleep_for = self.backoff_factor * (2 ** attempt)
                if sleep_for:
                    time.sleep(sleep_for)

        raise RuntimeError(f"GET {url!r} failed after {attempt_count} attempts") from last_error

    @staticmethod
    def _build_response(response: Response) -> HttpResponse:
        """Convert a `requests.Response` into our lightweight container."""

        payload: Any
        try:
            payload = response.json()
        except ValueError:
            payload = response.text

        return HttpResponse(
            status_code=response.status_code,
            data=payload,
            headers=dict(response.headers),
        )
