"""Entry point for the terminal dashboard application."""

from __future__ import annotations

import argparse
import logging
import time
from dataclasses import dataclass, field
from typing import Iterable, List

from terminal_dashboard.panels.weather import WeatherPanel
from terminal_dashboard.panels.headlines import HeadlinesPanel
from terminal_dashboard.panels.quote import QuotePanel
from terminal_dashboard.ui.layout import LayoutEngine


@dataclass
class DashboardConfig:
    """Collection of user-facing settings for the dashboard."""

    refresh_interval: float = 60.0
    panels: Iterable[str] = field(default_factory=lambda: ("weather", "headlines", "quote"))
    once: bool = False


class DashboardApp:
    """Coordinates data fetching and layout rendering."""

    def __init__(self, config: DashboardConfig) -> None:
        self.config = config
        self.layout = LayoutEngine()
        self.panel_registry = {
            "weather": WeatherPanel(),
            "headlines": HeadlinesPanel(),
            "quote": QuotePanel(),
        }

    def run(self) -> None:
        """Start the dashboard loop."""

        selected: List[str] = list(self.config.panels)
        active_panels = [self.panel_registry[name] for name in selected if name in self.panel_registry]
        if not active_panels:
            raise RuntimeError("No panels selected. Nothing to render yet.")

        try:
            while True:
                self._render_once(active_panels)
                if self.config.once:
                    break
                time.sleep(self.config.refresh_interval)
        except KeyboardInterrupt:
            print("\nExiting dashboard.")

    def _render_once(self, panels: List[object]) -> None:
        """Render all panels and handle unexpected exceptions."""

        try:
            self.layout.render(panels)
        except Exception:  # noqa: BLE001 - catch-all to keep loop alive
            logging.exception("Unexpected error while rendering dashboard")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the dashboard."""

    parser = argparse.ArgumentParser(description="Terminal dashboard for live snippets.")
    parser.add_argument(
        "--refresh",
        type=float,
        default=60.0,
        help="Refresh cadence in seconds (default: 60).",
    )
    parser.add_argument(
        "--panels",
        type=str,
        default="weather,headlines,quote",
        help="Comma-separated panels to display.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Render once and exit instead of looping.",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        help="Logging level (DEBUG, INFO, WARNING, ERROR).",
    )
    return parser.parse_args()


def build_config(args: argparse.Namespace) -> DashboardConfig:
    """Translate CLI args into a DashboardConfig instance."""

    panel_names = tuple(name.strip() for name in args.panels.split(",") if name.strip())
    return DashboardConfig(refresh_interval=args.refresh, panels=panel_names, once=args.once)


def main() -> None:
    """CLI entry point."""

    args = parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.WARNING))
    config = build_config(args)
    app = DashboardApp(config)
    app.run()


if __name__ == "__main__":
    main()
