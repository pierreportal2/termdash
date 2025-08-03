from __future__ import annotations

from typing import Any, Dict, List

import pytest

from terminal_dashboard.panels.headlines import Headline, HeadlinesPanel
from terminal_dashboard.panels.quote import QuotePanel
from terminal_dashboard.panels.weather import Observation, WeatherPanel
from terminal_dashboard.services.http import HttpResponse
from terminal_dashboard.ui.layout import LayoutEngine


class StubClient:
    def __init__(self, payload: Any) -> None:
        self.payload = payload
        self.calls: List[str] = []

    def get(self, url: str, *, params: Dict[str, Any] | None = None) -> HttpResponse:
        self.calls.append(url)
        return HttpResponse(status_code=200, data=self.payload, headers={})


class FailingClient:
    def get(self, url: str, *, params: Dict[str, Any] | None = None) -> HttpResponse:  # type: ignore[override]
        raise RuntimeError("boom")


def build_weather_payload() -> Dict[str, Any]:
    return {
        "current": {"temperature_2m": 21.5, "weather_code": 2},
        "hourly": {
            "time": ["2025-09-19T00:00", "2025-09-19T01:00", "2025-09-19T02:00"],
            "temperature_2m": [21.5, 20.1, 19.4],
        },
    }


def build_headlines_payload() -> Dict[str, Any]:
    return {
        "hits": [
            {
                "title": "Example story",
                "url": "https://example.com/story",
                "points": 123,
                "author": "alice",
                "num_comments": 45,
            }
        ]
    }


def build_quote_payload() -> List[Dict[str, Any]]:
    return [{"q": "Test your might", "a": "Raiden"}]


def test_weather_panel_renders_current_conditions(capsys: pytest.CaptureFixture[str]) -> None:
    panel = WeatherPanel(client=StubClient(build_weather_payload()), sample_hours=2)
    output = panel.render()
    assert "Weather @" in output
    assert "Partly cloudy" in output
    assert "21.5°C" in output
    assert output.count("→") == 2


def test_weather_panel_reuses_cached_observation_on_failure() -> None:
    panel = WeatherPanel(client=StubClient(build_weather_payload()))
    first = panel.render()
    assert "Partly cloudy" in first
    panel.client = FailingClient()  # type: ignore[assignment]
    second = panel.render()
    assert "Partly cloudy" in second
    assert "stale:" in second


def test_headlines_panel_renders_list() -> None:
    panel = HeadlinesPanel(client=StubClient(build_headlines_payload()), max_items=3)
    output = panel.render()
    assert "Top Headlines" in output
    assert "Example story" in output
    assert "example.com" in output


def test_headlines_panel_uses_cache_on_failure() -> None:
    panel = HeadlinesPanel(client=StubClient(build_headlines_payload()))
    first = panel.render()
    assert "Example story" in first
    panel.client = FailingClient()  # type: ignore[assignment]
    second = panel.render()
    assert "Example story" in second
    assert "stale:" in second


def test_quote_panel_renders_text() -> None:
    panel = QuotePanel(client=StubClient(build_quote_payload()))
    output = panel.render()
    assert "Quote of the Moment" in output
    assert '"Test your might"' in output
    assert "- Raiden" in output


def test_layout_engine_composes_panels(capsys: pytest.CaptureFixture[str]) -> None:
    class DummyPanel:
        title = "Dummy"

        def __init__(self, content: str) -> None:
            self.content = content

        def render(self) -> str:
            return self.content

    layout = LayoutEngine(use_rich=False)
    panels = [DummyPanel("alpha"), DummyPanel("beta")]
    layout.render(panels)
    captured = capsys.readouterr().out
    assert captured.count("Dummy") == 2
    assert "alpha" in captured
    assert "beta" in captured


def test_layout_engine_handles_render_errors(capsys: pytest.CaptureFixture[str]) -> None:
    class FailingPanel:
        title = "Failure"

        def render(self) -> str:
            raise RuntimeError("kaput")

    layout = LayoutEngine(use_rich=False)
    layout.render([FailingPanel()])
    captured = capsys.readouterr().out
    assert "panel error" in captured
