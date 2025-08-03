"""Weather panel backed by Open-Meteo."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Sequence, Tuple

from terminal_dashboard.services.http import HttpClient


_OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
_DEFAULT_COORDS = (40.7128, -74.0060)  # New York City fallback.
_WEATHER_CODES: Dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    95: "Thunderstorm",
    99: "Thunderstorm w/ hail",
}


@dataclass
class Observation:
    """Normalized snapshot of the current and near-term forecast."""

    temperature_c: Optional[float]
    weather_code: Optional[int]
    description: str
    hourly_samples: Tuple[Tuple[str, float], ...]


class WeatherPanel:
    """Fetches and renders weather information from Open-Meteo."""

    title = "Weather"

    def __init__(
        self,
        latitude: float | None = None,
        longitude: float | None = None,
        client: Optional[HttpClient] = None,
        sample_hours: int = 3,
    ) -> None:
        self.latitude, self.longitude = self._normalize_coordinates(latitude, longitude)
        self.client = client or HttpClient()
        self.sample_hours = max(sample_hours, 1)
        self._last_observation: Optional[Observation] = None

    @staticmethod
    def _normalize_coordinates(lat: float | None, lon: float | None) -> Tuple[float, float]:
        if lat is None or lon is None:
            return _DEFAULT_COORDS
        return lat, lon

    def fetch(self) -> Observation:
        """Fetch and normalize the current weather data."""

        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": "temperature_2m,weather_code",
            "hourly": "temperature_2m",
        }
        response = self.client.get(_OPEN_METEO_URL, params=params)
        data = response.data
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected response payload from Open-Meteo.")

        current = self._safe_dict(data.get("current"))
        hourly = self._safe_dict(data.get("hourly"))

        temp = self._maybe_float(current.get("temperature_2m"))
        code = self._maybe_int(current.get("weather_code"))
        desc = _WEATHER_CODES.get(code, "Unknown conditions") if code is not None else "Unknown conditions"
        hourly_samples = self._zip_hourly(hourly.get("time"), hourly.get("temperature_2m"))

        observation = Observation(
            temperature_c=temp,
            weather_code=code,
            description=desc,
            hourly_samples=hourly_samples,
        )
        self._last_observation = observation
        return observation

    @staticmethod
    def _safe_dict(value: Any) -> Dict[str, Any]:
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _maybe_float(value: Any) -> Optional[float]:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _maybe_int(value: Any) -> Optional[int]:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _zip_hourly(self, times: Any, temps: Any) -> Tuple[Tuple[str, float], ...]:
        if not self._is_sequence(times) or not self._is_sequence(temps):
            return tuple()
        pairs = []
        for time_iso, temp in zip(times, temps):
            if len(pairs) >= self.sample_hours:
                break
            try:
                pairs.append((str(time_iso), float(temp)))
            except (TypeError, ValueError):
                continue
        return tuple(pairs)

    def render(self) -> str:
        """Render the panel output, falling back to cached data on failure."""

        try:
            observation = self.fetch()
            stale_reason: Optional[str] = None
        except Exception as exc:  # noqa: BLE001 - render should never raise.
            observation = self._last_observation
            stale_reason = f"(stale: {exc})" if observation else None

        if observation is None:
            return "Weather: unavailable"

        header = f"Weather @ {self.latitude:.2f},{self.longitude:.2f}"
        temp_display = self._format_temperature(observation.temperature_c)
        lines = [header, f"Now: {temp_display} | {observation.description}"]

        if observation.hourly_samples:
            lines.append("Next hours:")
            for time_iso, temp in observation.hourly_samples:
                lines.append(f"  {time_iso[-5:]} → {temp:.1f}°C")

        if stale_reason:
            lines.append(stale_reason)

        return "\n".join(lines)

    @staticmethod
    def _format_temperature(value: Optional[float]) -> str:
        if value is None:
            return "?°C"
        return f"{value:.1f}°C"

    @staticmethod
    def _is_sequence(value: Any) -> bool:
        return isinstance(value, Sequence) and not isinstance(value, (str, bytes))
