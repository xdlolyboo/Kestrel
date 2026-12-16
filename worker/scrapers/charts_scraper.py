"""Apple Marketing Tools top-charts scraper."""

from __future__ import annotations

from contextlib import nullcontext
from typing import Any

import httpx

from worker.scrapers import DEFAULT_TIMEOUT, create_http_client

APPLE_CHARTS_URL = (
    "https://rss.marketingtools.apple.com/api/v2/{country}/apps/{chart}/{limit}/apps.json"
)


def fetch_apple_top_charts(
    top_charts_cfg: list[dict[str, Any]],
    client: httpx.Client | None = None,
) -> tuple[dict[str, dict[str, int]], list[str]]:
    """Fetch Apple App Store top charts and return {country: {app_id: rank}}."""
    charts_by_country: dict[str, dict[str, int]] = {}
    errors: list[str] = []

    if not top_charts_cfg:
        return charts_by_country, errors

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for entry in top_charts_cfg:
            country = str(entry.get("country") or "tr").strip().lower()
            chart = str(entry.get("chart") or entry.get("chart_name") or "top-free").strip()
            limit = int(entry.get("limit") or 100)
            url = APPLE_CHARTS_URL.format(country=country, chart=chart, limit=limit)
            try:
                resp = http.get(url, timeout=DEFAULT_TIMEOUT)
                resp.raise_for_status()
                payload = resp.json()
                results = payload.get("feed", {}).get("results") or []
            except Exception as exc:
                errors.append(f"apple_charts:{country}:{chart}: {exc}")
                continue

            country_map = charts_by_country.setdefault(country, {})
            for rank, item in enumerate(results, start=1):
                app_id = str(item.get("id") or "").strip()
                if not app_id:
                    continue
                if app_id not in country_map or rank < country_map[app_id]:
                    country_map[app_id] = rank

    return charts_by_country, errors
