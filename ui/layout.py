"""Layout scaffolding for the terminal dashboard."""

from __future__ import annotations

from typing import Iterable, List, Tuple

try:
    from rich.columns import Columns
    from rich.console import Console
    from rich.panel import Panel

    _RICH_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    Console = None  # type: ignore[assignment]
    Columns = None  # type: ignore[assignment]
    Panel = None  # type: ignore[assignment]
    _RICH_AVAILABLE = False


class LayoutEngine:
    """Composes and renders panel output."""

    def __init__(self, use_rich: bool | None = None) -> None:
        self.use_rich = use_rich if use_rich is not None else _RICH_AVAILABLE
        self._console = Console() if self.use_rich and Console else None

    def render(self, panels: Iterable[object]) -> None:
        """Render each panel with spacing between blocks."""

        entries: List[Tuple[str, str]] = []
        for panel in panels:
            title = getattr(panel, "title", panel.__class__.__name__)
            render_fn = getattr(panel, "render", None)
            if callable(render_fn):
                try:
                    fragment = render_fn()
                except Exception as exc:  # noqa: BLE001 - swallow panel rendering errors
                    fragment = f"[panel error: {exc}]"
            else:
                fragment = "[unrenderable panel]"
            fragment = (fragment or "").strip()
            if fragment:
                entries.append((str(title), fragment))

        if not entries:
            print("[no panels to display]")
            return

        if self._console:
            rich_panels = [Panel(content, title=title, border_style="cyan") for title, content in entries]
            self._console.print(Columns(rich_panels, expand=True))
        else:
            rendered_blocks = []
            for title, content in entries:
                separator = "=" * len(title)
                rendered_blocks.append(f"{title}\n{separator}\n{content}")
            print("\n\n".join(rendered_blocks))
