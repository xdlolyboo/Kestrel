"""Weekly competitive intelligence digest synthesis and Slack/Discord delivery."""

from __future__ import annotations

import logging
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from worker.analyzer import MockAnalyzer, OpenRouterClient
from worker.config import WorkerSettings
from worker.prompts import build_weekly_digest_prompt
from worker.schemas import WeeklyDigestLLMOutput

logger = logging.getLogger(__name__)

_VALID_SECTORS = ("all", "fintech", "gaming", "mobile_apps")


def _truncate(text: str, max_len: int) -> str:
    value = str(text or "").strip()
    if len(value) <= max_len:
        return value
    return f"{value[: max_len - 3].rstrip()}..."


def _should_use_mock(settings: WorkerSettings, dry_run: bool) -> bool:
    api_key = (settings.openrouter_api_key or "").strip()
    return dry_run or not api_key or api_key == "sk-or-v1-your-key"


def send_slack_webhook(
    webhook_url: str,
    digest: dict[str, Any],
    client: httpx.Client | None = None,
) -> bool:
    """Deliver formatted weekly digest to a Slack incoming webhook."""
    url = (webhook_url or "").strip()
    if not url:
        return False

    title = str(digest.get("title") or "Haftalık PM Rekabet Özeti")
    week_start = str(digest.get("week_start") or "")
    week_end = str(digest.get("week_end") or "")
    sector = str(digest.get("sector") or "all")
    summary = _truncate(str(digest.get("summary_markdown") or ""), 2800)
    highlights = list(digest.get("highlights") or [])

    blocks: list[dict[str, Any]] = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": _truncate(title, 150)},
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"*Dönem:* {week_start} – {week_end}  |  *Sektör:* `{sector}`",
                }
            ],
        },
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": summary or "Özet mevcut değil."},
        },
    ]

    if highlights:
        blocks.append({"type": "divider"})
        for hl in highlights[:6]:
            company = str(hl.get("company_name") or "Rakip")
            headline = str(hl.get("headline") or "")
            impact = hl.get("impact_score", 3)
            sig = str(hl.get("signal_type") or "market_move")
            takeaway = str(hl.get("takeaway") or "")
            line = (
                f"*[{company}] {headline}* (Etki: {impact}/5 • `{sig}`)\n"
                f"{takeaway}"
            )
            blocks.append(
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": _truncate(line, 2900)},
                }
            )

    payload = {"text": title, "blocks": blocks}
    ctx = nullcontext(client) if client is not None else httpx.Client(timeout=15.0)
    try:
        with ctx as http:
            resp = http.post(url, json=payload)
            if 200 <= resp.status_code < 300:
                return True
            logger.warning(
                "Slack webhook returned HTTP %s: %s", resp.status_code, resp.text[:200]
            )
            return False
    except httpx.HTTPError as exc:
        logger.warning("Slack webhook delivery failed: %s", exc)
        return False


def send_discord_webhook(
    webhook_url: str,
    digest: dict[str, Any],
    client: httpx.Client | None = None,
) -> bool:
    """Deliver formatted weekly digest to a Discord incoming webhook."""
    url = (webhook_url or "").strip()
    if not url:
        return False

    title = _truncate(str(digest.get("title") or "Haftalık PM Rekabet Özeti"), 256)
    week_start = str(digest.get("week_start") or "")
    week_end = str(digest.get("week_end") or "")
    sector = str(digest.get("sector") or "all")
    summary = _truncate(str(digest.get("summary_markdown") or ""), 4000)
    highlights = list(digest.get("highlights") or [])

    fields: list[dict[str, Any]] = []
    for hl in highlights[:10]:
        company = str(hl.get("company_name") or "Rakip")
        headline = str(hl.get("headline") or "")
        impact = hl.get("impact_score", 3)
        sig = str(hl.get("signal_type") or "market_move")
        takeaway = str(hl.get("takeaway") or "")
        fields.append(
            {
                "name": _truncate(f"[{company}] {headline} ({impact}/5 • {sig})", 256),
                "value": _truncate(takeaway or "-", 1024),
                "inline": False,
            }
        )

    payload = {
        "content": f"**{title}**",
        "embeds": [
            {
                "title": title,
                "description": summary or "Özet mevcut değil.",
                "color": 3447003,
                "fields": fields,
                "footer": {"text": f"Dönem: {week_start} – {week_end} | Sektör: {sector}"},
            }
        ],
    }
    ctx = nullcontext(client) if client is not None else httpx.Client(timeout=15.0)
    try:
        with ctx as http:
            resp = http.post(url, json=payload)
            if 200 <= resp.status_code < 300:
                return True
            logger.warning(
                "Discord webhook returned HTTP %s: %s",
                resp.status_code,
                resp.text[:200],
            )
            return False
    except httpx.HTTPError as exc:
        logger.warning("Discord webhook delivery failed: %s", exc)
        return False


_SECTOR_RADAR_NAMES: dict[str, str] = {
    "fintech": "Fintech Ekosistem Radarı",
    "gaming": "Mobil Oyun Ekosistem Radarı",
    "mobile_apps": "Mobil Uygulama & Platform Radarı",
}


def _enrich_insights_with_companies(
    insights: list[dict[str, Any]], companies: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    by_id = {str(c["id"]): c for c in companies if c.get("id")}
    enriched: list[dict[str, Any]] = []
    for ins in insights:
        copy = dict(ins)
        cid = str(ins.get("company_id") or "")
        company = by_id.get(cid)
        if company:
            copy.setdefault("company_slug", company.get("slug") or "unknown")
            copy.setdefault("company_name", company.get("name") or "Rakip")
        elif ins.get("signal_type") == "regulatory":
            copy.setdefault("company_slug", "regulatory")
            copy.setdefault("company_name", "BDDK / TCMB Radarı")
        else:
            inferred_sector: str | None = None
            for snippet in ins.get("evidence_snippets") or []:
                if isinstance(snippet, dict) and snippet.get("sector") in _SECTOR_RADAR_NAMES:
                    inferred_sector = str(snippet["sector"])
                    break
            if inferred_sector:
                copy.setdefault("company_slug", "sector_radar")
                copy.setdefault("company_name", _SECTOR_RADAR_NAMES[inferred_sector])
            else:
                copy.setdefault("company_slug", "regulatory")
                copy.setdefault("company_name", "Regülasyon Radarı")
        enriched.append(copy)
    return enriched


def generate_and_send_weekly_digest(
    repo: Any,
    settings: WorkerSettings,
    sector: str = "all",
    dry_run: bool = False,
) -> tuple[dict[str, Any] | None, int, list[str]]:
    """Synthesize a weekly digest from the last 7 days of insights and send webhooks."""
    if sector not in _VALID_SECTORS:
        raise ValueError(f"Invalid digest sector '{sector}'. Expected one of {_VALID_SECTORS}")

    today = datetime.now(UTC).date()
    week_end = today.isoformat()
    week_start = (today - timedelta(days=6)).isoformat()

    insights = repo.get_recent_insights(
        days=7, sector=None if sector == "all" else sector
    )
    if not insights:
        return None, 0, []

    companies = repo.list_companies(enabled_only=False)
    enriched_insights = _enrich_insights_with_companies(insights, companies)

    errors: list[str] = []
    llm_requests_used = 0
    use_mock = _should_use_mock(settings, dry_run)

    try:
        if use_mock:
            digest_out = MockAnalyzer().generate_weekly_digest(
                enriched_insights, week_start, week_end
            )
        else:
            client = OpenRouterClient(settings)
            sys_prompt, user_prompt = build_weekly_digest_prompt(
                enriched_insights, week_start, week_end
            )
            digest_out, _model_used = client.generate_structured(
                sys_prompt, user_prompt, WeeklyDigestLLMOutput
            )
            llm_requests_used = client.requests_used
    except Exception as exc:
        errors.append(f"digest:llm: {exc}")
        logger.exception("Weekly digest synthesis failed")
        return None, 0, errors

    digest_record: dict[str, Any] = {
        "week_start": week_start,
        "week_end": week_end,
        "sector": sector,
        "title": digest_out.title,
        "summary_markdown": digest_out.summary_markdown,
        "highlights": [h.model_dump() for h in digest_out.highlights],
        "insight_ids": [str(ins["id"]) for ins in insights if ins.get("id")],
        "webhook_sent_at": None,
    }

    saved = repo.upsert_weekly_digest(digest_record)

    if not dry_run:
        sent_any = False
        slack_url = (settings.slack_webhook_url or "").strip()
        discord_url = (settings.discord_webhook_url or "").strip()

        if slack_url:
            if send_slack_webhook(slack_url, saved):
                sent_any = True
            else:
                errors.append("digest:slack_webhook_failed")

        if discord_url:
            if send_discord_webhook(discord_url, saved):
                sent_any = True
            else:
                errors.append("digest:discord_webhook_failed")

        if sent_any:
            saved["webhook_sent_at"] = datetime.now(UTC).isoformat()
            saved = repo.upsert_weekly_digest(saved)

    return saved, llm_requests_used, errors


__all__ = [
    "generate_and_send_weekly_digest",
    "send_discord_webhook",
    "send_slack_webhook",
]
