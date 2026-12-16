"""LLM synthesis engine with OpenRouter fallback chain and deterministic MockAnalyzer."""

from __future__ import annotations

import json
import logging
import random
import re
import time
from collections.abc import Callable
from contextlib import nullcontext
from datetime import UTC, datetime
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from worker.config import WorkerSettings
from worker.prompts import (
    build_company_batch_prompt,
    build_regulatory_prompt,
    build_sector_radar_prompt,
    is_anomaly_flagged,
)
from worker.schemas import (
    BatchAnalysisResponse,
    DigestHighlight,
    InsightLLMOutput,
    SentimentBreakdown,
    SignalType,
    TargetMetric,
    WeeklyDigestLLMOutput,
)

logger = logging.getLogger(__name__)

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODELS = [
    "nvidia/nemotron-3.5-lightning:free",
    "z-ai/glm-5.3:free",
    "google/gemma-4-26b-a4b-it:free",
    "openrouter/free",
]

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)

TModel = TypeVar("TModel", bound=BaseModel)


class BudgetExceededError(RuntimeError):
    """Raised when max_llm_requests_per_run budget is exhausted."""


def _find_first_json_object(text: str) -> str | None:
    """Locate the first balanced JSON object substring while respecting string literals."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return None


def extract_json_payload(text: str) -> dict[str, Any]:
    """Strip reasoning tags / markdown fences and extract a valid JSON object."""
    if not text or not text.strip():
        raise ValueError("Empty LLM response text")

    cleaned = _THINK_BLOCK_RE.sub("", text).strip()

    candidates: list[str] = []
    for match in _CODE_FENCE_RE.finditer(cleaned):
        fenced = match.group(1).strip()
        if fenced:
            candidates.append(fenced)
    candidates.append(cleaned)

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        balanced = _find_first_json_object(candidate)
        if balanced:
            try:
                parsed = json.loads(balanced)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass

    raise ValueError("Could not extract a valid JSON object from LLM response")


def _to_iso_str(value: Any) -> str:
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=UTC)
        return dt.isoformat()
    if isinstance(value, str) and value.strip():
        return value.strip()
    return datetime.now(UTC).isoformat()


def _make_excerpt(text: str, max_len: int = 240) -> str:
    cleaned = " ".join(str(text or "").split())
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[: max_len - 3].rstrip()}..."


def _rank_fallback_item(item: dict[str, Any]) -> tuple[int, str]:
    meta = item.get("metadata") or {}
    itype = item.get("item_type")
    if is_anomaly_flagged(meta):
        rank = 0
    elif itype in ("release_note", "page_diff", "regulatory"):
        rank = 1
    elif itype == "store_review":
        rating = meta.get("rating")
        rank = 2 if isinstance(rating, (int, float)) and rating <= 3 else 4
    else:
        rank = 3
    return (rank, str(item.get("published_at") or ""))


def build_evidence_snippets(
    item_ids: list[str], items_by_id: dict[str, dict[str, Any]]
) -> tuple[list[str], list[dict[str, Any]]]:
    """Validate LLM-selected evidence IDs against input items and build snippets.

    Filters out any hallucinated UUID not present in ``items_by_id``. If none
    remain, falls back to the top 1-3 input items so every insight stays grounded.
    """
    valid_ids: list[str] = []
    seen: set[str] = set()
    for raw_id in item_ids:
        key = str(raw_id).strip()
        if key in items_by_id and key not in seen:
            seen.add(key)
            valid_ids.append(key)

    if not valid_ids and items_by_id:
        ranked = sorted(items_by_id.values(), key=_rank_fallback_item)
        valid_ids = [str(item["id"]) for item in ranked[:3] if item.get("id")]

    snippets: list[dict[str, Any]] = []
    for item_id in valid_ids:
        item = items_by_id[item_id]
        meta = dict(item.get("metadata") or {})
        raw_rating = meta.get("rating")
        rating: int | None = (
            int(raw_rating) if isinstance(raw_rating, (int, float)) else None
        )
        excerpt_source = str(item.get("content") or item.get("title") or "")
        snippet: dict[str, Any] = {
            "item_id": item_id,
            "item_type": str(item.get("item_type") or "news"),
            "source_name": str(item.get("source_name") or ""),
            "title": str(item.get("title") or ""),
            "excerpt": _make_excerpt(excerpt_source),
            "url": str(item.get("url") or ""),
            "rating": rating,
            "published_at": _to_iso_str(item.get("published_at")),
        }
        if meta.get("sector"):
            snippet["sector"] = str(meta["sector"])
        if meta.get("region"):
            snippet["region"] = str(meta["region"])
        snippets.append(snippet)

    return valid_ids, snippets


class OpenRouterClient:
    """OpenRouter chat completion client with model fallback and jittered backoff."""

    def __init__(
        self,
        settings: WorkerSettings,
        *,
        client: httpx.Client | None = None,
        max_retries_per_model: int = 0,
        base_backoff_seconds: float = 1.5,
        request_timeout_seconds: float = 60.0,
        model_cooldown_seconds: float = 180.0,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self.api_key = (settings.openrouter_api_key or "").strip()
        self.models = settings.model_list or list(DEFAULT_MODELS)
        self.max_requests = max(1, int(settings.max_llm_requests_per_run))
        self.requests_used = 0
        self._client = client
        self._max_retries_per_model = max(0, max_retries_per_model)
        self._base_backoff_seconds = max(0.0, base_backoff_seconds)
        self._request_timeout_seconds = max(1.0, float(request_timeout_seconds))
        self._model_cooldown_seconds = max(0.0, float(model_cooldown_seconds))
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn
        self._unavailable_models: set[str] = set()
        self._cooldown_until: dict[str, float] = {}
        self._reasoning_mandatory_models: set[str] = set()

    def _backoff(self, attempt: int, retry_after_header: str | None = None) -> None:
        if self._base_backoff_seconds <= 0:
            return
        delay = self._base_backoff_seconds * (2**attempt) + random.uniform(0.0, 0.5)
        if retry_after_header:
            try:
                parsed = float(retry_after_header.strip())
                if parsed > 0:
                    delay = max(delay, min(parsed, 15.0))
            except ValueError:
                pass
        self._sleep(delay)

    @staticmethod
    def _is_hard_quota_exhausted(status_code: int, body_text: str) -> bool:
        if status_code == 402:
            return True
        if status_code != 429:
            return False
        lowered = body_text.lower()
        return any(
            marker in lowered
            for marker in (
                "free-models-per-day",
                "daily limit",
                "insufficient credits",
                "quota exceeded",
            )
        )

    def _ordered_candidate_models(self) -> list[str]:
        """Return available models with healthy ones first and cooled-down ones last."""
        now = self._monotonic()
        ready: list[str] = []
        cooled: list[tuple[float, str]] = []
        for model_name in self.models:
            if model_name in self._unavailable_models:
                continue
            until = self._cooldown_until.get(model_name, 0.0)
            if until > now:
                cooled.append((until, model_name))
            else:
                ready.append(model_name)
        cooled.sort(key=lambda pair: pair[0])
        return ready + [m for _, m in cooled]

    def _mark_model_cooldown(self, model_name: str) -> None:
        if self._model_cooldown_seconds > 0:
            self._cooldown_until[model_name] = (
                self._monotonic() + self._model_cooldown_seconds
            )

    def _read_response_with_deadline(
        self,
        resp: httpx.Response,
        model_name: str,
        deadline: float,
    ) -> bytes:
        """Read streamed bytes while enforcing a hard wall-clock deadline against keepalives."""
        chunks: list[bytes] = []
        for chunk in resp.iter_bytes():
            if self._monotonic() > deadline:
                raise httpx.ReadTimeout(
                    f"OpenRouter {model_name} exceeded {self._request_timeout_seconds:.0f}s wall-clock deadline"
                )
            if chunk:
                chunks.append(chunk)
        if self._monotonic() > deadline:
            raise httpx.ReadTimeout(
                f"OpenRouter {model_name} exceeded {self._request_timeout_seconds:.0f}s wall-clock deadline"
            )
        return b"".join(chunks)

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[TModel],
    ) -> tuple[TModel, str]:
        """Call OpenRouter across configured fallback models and validate JSON output."""
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is missing")

        last_error: Exception | None = None
        read_timeout = min(30.0, self._request_timeout_seconds)
        ctx = (
            nullcontext(self._client)
            if self._client is not None
            else httpx.Client(
                timeout=httpx.Timeout(
                    connect=15.0,
                    read=read_timeout,
                    write=15.0,
                    pool=15.0,
                )
            )
        )

        with ctx as http:
            for model_name in self._ordered_candidate_models():
                attempt = 0
                reasoning_retried = False
                while attempt <= self._max_retries_per_model:
                    if self.requests_used >= self.max_requests:
                        raise BudgetExceededError(
                            f"LLM request budget exhausted ({self.requests_used}/{self.max_requests})"
                        )

                    self.requests_used += 1
                    deadline = self._monotonic() + self._request_timeout_seconds
                    request_body: dict[str, Any] = {
                        "model": model_name,
                        "temperature": 0.2,
                        "max_tokens": 8192,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    }
                    if model_name not in self._reasoning_mandatory_models:
                        request_body["reasoning"] = {"enabled": False}
                    try:
                        with http.stream(
                            "POST",
                            OPENROUTER_CHAT_URL,
                            headers={
                                "Authorization": f"Bearer {self.api_key}",
                                "Content-Type": "application/json",
                                "HTTP-Referer": "https://kestrel.app",
                                "X-Title": "Kestrel Competitive Intelligence",
                            },
                            json=request_body,
                        ) as resp:
                            status_code = resp.status_code
                            retry_after = resp.headers.get("Retry-After")
                            body_bytes = self._read_response_with_deadline(
                                resp, model_name, deadline
                            )
                        body_text = body_bytes.decode("utf-8", errors="replace")

                        if self._is_hard_quota_exhausted(status_code, body_text):
                            raise BudgetExceededError(
                                f"OpenRouter quota exhausted (HTTP {status_code}): {body_text[:200]}"
                            )

                        if status_code == 429 or status_code >= 500:
                            last_error = RuntimeError(
                                f"OpenRouter {model_name} HTTP {status_code}: {body_text[:200]}"
                            )
                            if attempt < self._max_retries_per_model:
                                self._backoff(attempt, retry_after)
                                attempt += 1
                                continue
                            self._mark_model_cooldown(model_name)
                            break

                        if status_code in (401, 403):
                            raise RuntimeError(
                                f"OpenRouter authentication failed (HTTP {status_code})"
                            )

                        if status_code == 404:
                            self._unavailable_models.add(model_name)
                            self.requests_used = max(0, self.requests_used - 1)
                            logger.warning(
                                "OpenRouter model unavailable (HTTP 404), skipping for remainder of run: %s",
                                model_name,
                            )
                            last_error = RuntimeError(
                                f"OpenRouter {model_name} HTTP 404: {body_text[:200]}"
                            )
                            break

                        if (
                            status_code == 400
                            and "reasoning" in request_body
                            and not reasoning_retried
                            and "reasoning" in body_text.lower()
                        ):
                            self._reasoning_mandatory_models.add(model_name)
                            self.requests_used = max(0, self.requests_used - 1)
                            reasoning_retried = True
                            logger.info(
                                "OpenRouter model %s requires reasoning; retrying without reasoning.enabled=false",
                                model_name,
                            )
                            continue

                        if status_code >= 400:
                            last_error = RuntimeError(
                                f"OpenRouter {model_name} HTTP {status_code}: {body_text[:200]}"
                            )
                            break

                        data = json.loads(body_text)
                        if not isinstance(data, dict):
                            raise ValueError(
                                f"Unexpected non-object JSON payload from {model_name}"
                            )
                        if data.get("error"):
                            err_msg = str(data["error"])
                            if self._is_hard_quota_exhausted(429, err_msg):
                                raise BudgetExceededError(
                                    f"OpenRouter quota exhausted: {err_msg[:200]}"
                                )
                            raise ValueError(
                                f"OpenRouter error payload from {model_name}: {err_msg[:200]}"
                            )
                        choices = data.get("choices") or []
                        if not choices:
                            raise ValueError(f"Empty choices returned by {model_name}")
                        routed_model = str(data.get("model") or model_name)
                        finish_reason = choices[0].get("finish_reason")
                        content = str(
                            (choices[0].get("message") or {}).get("content") or ""
                        )
                        if not content.strip():
                            raise ValueError(
                                f"Empty LLM response text (routed={routed_model}, finish_reason={finish_reason})"
                            )
                        payload = extract_json_payload(content)
                        validated = response_model.model_validate(payload)
                        self._cooldown_until.pop(model_name, None)
                        logger.info(
                            "OpenRouter synthesis succeeded: model=%s routed=%s used=%d/%d",
                            model_name,
                            routed_model,
                            self.requests_used,
                            self.max_requests,
                        )
                        return validated, model_name

                    except httpx.TimeoutException as exc:
                        last_error = exc
                        self._mark_model_cooldown(model_name)
                        logger.warning(
                            "OpenRouter timed out for %s after %.0fs; falling back to next model: %s",
                            model_name,
                            self._request_timeout_seconds,
                            exc,
                        )
                        break
                    except (httpx.HTTPError, ValueError, ValidationError) as exc:
                        last_error = exc
                        logger.warning(
                            "OpenRouter attempt %s failed for %s: %s",
                            attempt + 1,
                            model_name,
                            exc,
                        )
                        if attempt < self._max_retries_per_model:
                            self._backoff(attempt)
                            attempt += 1
                            continue
                        break

        raise RuntimeError(
            f"All OpenRouter fallback models failed. Last error: {last_error}"
        )


class MockAnalyzer:
    """Deterministic Turkish PM insight generator for --dry-run and offline runs."""

    model_name = "mock-analyzer"

    def analyze_company_batch(
        self, company: dict[str, Any], raw_items: list[dict[str, Any]]
    ) -> BatchAnalysisResponse:
        """Correlate release notes/page diffs with store reviews and news in Turkish."""
        if not raw_items:
            return BatchAnalysisResponse(insights=[])

        company_name = str(company.get("name") or company.get("slug") or "Rakip")
        sector = str(company.get("sector") or "fintech")

        release_items = [
            it for it in raw_items if it.get("item_type") == "release_note"
        ]
        diff_items = [it for it in raw_items if it.get("item_type") == "page_diff"]
        review_items = [
            it for it in raw_items if it.get("item_type") == "store_review"
        ]
        youtube_items = [it for it in raw_items if it.get("item_type") == "youtube_video"]
        blog_items = [it for it in raw_items if it.get("item_type") == "blog_post"]
        news_items = [it for it in raw_items if it.get("item_type") == "news"]

        correlated_version: str | None = None
        rating_delta: float | None = None
        has_anomaly = False

        for item in raw_items:
            meta = item.get("metadata") or {}
            if correlated_version is None and meta.get("version"):
                correlated_version = str(meta["version"])
            if rating_delta is None and isinstance(meta.get("rating_delta"), (int, float)):
                rating_delta = round(float(meta["rating_delta"]), 2)
            if is_anomaly_flagged(meta):
                has_anomaly = True

        low_reviews = [
            r
            for r in review_items
            if isinstance((r.get("metadata") or {}).get("rating"), (int, float))
            and float((r.get("metadata") or {})["rating"]) <= 3
        ]
        high_reviews = [
            r
            for r in review_items
            if isinstance((r.get("metadata") or {}).get("rating"), (int, float))
            and float((r.get("metadata") or {})["rating"]) >= 4
        ]

        # Determine dominant signal_type and target_metric from batch composition
        signal_type: SignalType
        target_metric: TargetMetric
        if diff_items and any(
            (d.get("metadata") or {}).get("page_type") == "pricing"
            or "fiyat" in (d.get("title") or "").lower()
            or "komisyon" in (d.get("content") or "").lower()
            or "pricing" in (d.get("title") or "").lower()
            for d in diff_items
        ):
            signal_type = "pricing_change"
            target_metric = "Monetization"
        elif release_items and low_reviews:
            signal_type = "ux_friction" if has_anomaly or len(low_reviews) >= 2 else "feature_launch"
            target_metric = "Retention"
        elif release_items:
            if sector == "gaming":
                signal_type = "liveops"
                target_metric = "Engagement"
            elif sector == "mobile_apps":
                signal_type = "monetization" if "pro" in (release_items[0].get("content") or "").lower() else "feature_launch"
                target_metric = "Monetization" if signal_type == "monetization" else "Activation"
            else:
                signal_type = "feature_launch"
                target_metric = "Activation"
        elif diff_items or blog_items:
            signal_type = "feature_launch"
            target_metric = "Acquisition"
        elif low_reviews:
            signal_type = "ux_friction"
            target_metric = "Retention"
        elif youtube_items:
            signal_type = "liveops" if sector == "gaming" else "feature_launch"
            target_metric = "Engagement" if sector == "gaming" else "Acquisition"
        else:
            signal_type = "market_move"
            target_metric = "Acquisition"

        # Sentiment scoring based on review ratings and anomalies
        if low_reviews and high_reviews:
            dominant_sentiment = "mixed"
            sentiment_score = 0.48
        elif low_reviews or has_anomaly:
            dominant_sentiment = "negative"
            sentiment_score = 0.28
        elif high_reviews or release_items or blog_items:
            dominant_sentiment = "positive"
            sentiment_score = 0.76
        else:
            dominant_sentiment = "mixed"
            sentiment_score = 0.55

        top_complaints = [
            _make_excerpt(str(r.get("title") or r.get("content") or ""), 90)
            for r in low_reviews[:3]
        ]
        top_praises = [
            _make_excerpt(str(r.get("title") or r.get("content") or ""), 90)
            for r in high_reviews[:2]
        ]
        if not top_praises and release_items:
            top_praises = [
                _make_excerpt(str(release_items[0].get("title") or "Yeni sürüm özellikleri"), 90)
            ]

        # Impact score calibration
        impact_score = 3
        if has_anomaly or (rating_delta is not None and rating_delta <= -0.15):
            impact_score = 5
        elif (release_items or diff_items) and low_reviews or release_items or diff_items or len(raw_items) >= 4:
            impact_score = 4
        elif len(raw_items) == 1 and not low_reviews:
            impact_score = 2

        anchor = (release_items or diff_items or blog_items or youtube_items or news_items or review_items)[0]
        anchor_title = _make_excerpt(str(anchor.get("title") or ""), 75)

        if release_items and low_reviews:
            ver_label = f" ({correlated_version})" if correlated_version else ""
            title = f"{company_name}{ver_label} güncellemesi sonrası kullanıcı sürtünmesi ve tepki analizi"
            feature_summary = (
                f"{company_name}, '{anchor_title}' güncellemesini yayınladı; ancak mağaza yorumlarında "
                f"{len(low_reviews)} adet düşük puanlı (1-3★) geri bildirim ile performans/akış şikayetleri öne çıktı."
            )
            pm_takeaway = (
                f"{company_name} örneğindeki sürüm-yorum korelasyonunu dikkate alarak benzer özellik "
                "yayınlarında kademeli rollout (feature flag) ve hata izleme eşiklerini sıkılaştırın."
            )
        elif diff_items:
            title = f"{company_name} web/ürün sayfası değişikliği tespit edildi"
            feature_summary = (
                f"{company_name} tarafında '{anchor_title}' kapsamında ürün/fiyatlama içeriğinde "
                "güncelleme yakalandı."
            )
            pm_takeaway = (
                f"{company_name} konumlandırma ve fiyat şeffaflığı değişikliğini kendi değer önerimiz "
                "ve dönüşüm hunimizle kıyaslayarak A/B test fırsatlarını değerlendirin."
            )
        elif low_reviews:
            title = f"{company_name} kullanıcı yorumlarında belirgin UX sürtünmesi"
            feature_summary = (
                f"{company_name} mağaza geri bildirimlerinde {len(low_reviews)} adet 1-3★ yorumda "
                "temel akışlarda tıkanma ve beklenti uyumsuzluğu raporlandı."
            )
            pm_takeaway = (
                "Kullanıcıların en sık dile getirdiği sürtünme noktalarını kendi onboarding ve "
                "çekirdek işlem akışlarımızda proaktif olarak denetleyin."
            )
        else:
            title = f"{company_name}: {anchor_title}"
            feature_summary = (
                f"{company_name} için son dönemde {len(raw_items)} adet ürün/pazar sinyali derlendi: "
                f"{_make_excerpt(str(anchor.get('content') or anchor_title), 140)}"
            )
            pm_takeaway = (
                f"{company_name} hamlesinin hedef metrik ({target_metric}) üzerindeki olası etkisini "
                "yol haritası önceliklendirme toplantısında değerlendirin."
            )

        evidence_pool = (
            release_items[:2]
            + diff_items[:2]
            + low_reviews[:2]
            + youtube_items[:1]
            + blog_items[:1]
            + news_items[:1]
            + high_reviews[:1]
        )
        evidence_ids: list[str] = []
        seen: set[str] = set()
        for item in evidence_pool:
            iid = str(item.get("id") or "")
            if iid and iid not in seen:
                seen.add(iid)
                evidence_ids.append(iid)
            if len(evidence_ids) >= 5:
                break

        insight = InsightLLMOutput(
            title=title,
            signal_type=signal_type,
            feature_summary=feature_summary,
            target_metric=target_metric,
            sentiment_breakdown=SentimentBreakdown(
                dominant_sentiment=dominant_sentiment,
                sentiment_score=sentiment_score,
                top_complaints=top_complaints,
                top_praises=top_praises,
            ),
            pm_takeaway=pm_takeaway,
            impact_score=impact_score,
            correlated_version=correlated_version,
            rating_delta=rating_delta,
            evidence_item_ids=evidence_ids,
        )
        return BatchAnalysisResponse(insights=[insight])

    def analyze_regulatory_batch(
        self, raw_items: list[dict[str, Any]], tracked_companies: list[dict[str, Any]]
    ) -> BatchAnalysisResponse:
        """Generate deterministic Turkish regulatory PM insights."""
        if not raw_items:
            return BatchAnalysisResponse(insights=[])

        first = raw_items[0]
        source = str(first.get("source_name") or "BDDK/TCMB")
        fintech_names = [
            str(c.get("name"))
            for c in tracked_companies
            if c.get("sector") == "fintech" and c.get("name")
        ][:4]
        impacted_str = ", ".join(fintech_names) if fintech_names else "fintech oyuncuları"

        evidence_ids = [str(it["id"]) for it in raw_items[:4] if it.get("id")]
        insight = InsightLLMOutput(
            title=f"{source} düzenleme sinyali: {_make_excerpt(str(first.get('title') or 'Yeni regülasyon duyurusu'), 65)}",
            signal_type="regulatory",
            feature_summary=(
                f"{source} kaynaklı {len(raw_items)} adet düzenleme duyurusu tespit edildi. "
                f"Değişiklik özellikle {impacted_str} için uyum ve kimlik doğrulama akışlarını etkileyebilir."
            ),
            target_metric="Trust/Compliance",
            sentiment_breakdown=SentimentBreakdown(
                dominant_sentiment="mixed",
                sentiment_score=0.45,
                top_complaints=["Ek KYC/uyum adımlarının onboarding süresini uzatma riski"],
                top_praises=["Sektörde standartlaşma ve kullanıcı güveninin güçlenmesi"],
            ),
            pm_takeaway=(
                "Uyumluluk ve hukuk ekipleriyle regülasyon takvimini netleştirip KYC/onay "
                "akışlarında sürtünmeyi en aza indirecek ürün tasarımını erkenden planlayın."
            ),
            impact_score=4,
            correlated_version=None,
            rating_delta=None,
            evidence_item_ids=evidence_ids,
        )
        return BatchAnalysisResponse(insights=[insight])

    def analyze_sector_radar_batch(
        self,
        sector: str,
        raw_items: list[dict[str, Any]],
        tracked_companies: list[dict[str, Any]],
    ) -> BatchAnalysisResponse:
        """Generate deterministic Turkish PM sector radar insights for unassigned signals."""
        if not raw_items:
            return BatchAnalysisResponse(insights=[])

        first = raw_items[0]
        source = str(first.get("source_name") or "Sektör Radarı")
        anchor_title = _make_excerpt(str(first.get("title") or "Sektör gelişmesi"), 65)
        sector_companies = [
            str(c.get("name"))
            for c in tracked_companies
            if c.get("sector") == sector and c.get("name")
        ][:4]
        impacted_str = ", ".join(sector_companies) if sector_companies else sector

        combined_text = " ".join(
            f"{it.get('title', '')} {it.get('content', '')}".lower() for it in raw_items
        )
        signal_type: SignalType
        target_metric: TargetMetric
        if any(kw in combined_text for kw in ("paywall", "subscription", "pricing", "monetiz", "abonelik", "fiyat")):
            signal_type = "monetization"
            target_metric = "Monetization"
        elif sector == "gaming" and any(kw in combined_text for kw in ("liveops", "event", "season", "etkinlik")):
            signal_type = "liveops"
            target_metric = "Engagement"
        elif any(kw in combined_text for kw in ("launch", "release", "storekit", "sdk", "api", "yeni")):
            signal_type = "feature_launch"
            target_metric = "Activation"
        else:
            signal_type = "market_move"
            target_metric = "Acquisition"

        sector_labels = {
            "fintech": "Fintech",
            "gaming": "Mobil Oyun",
            "mobile_apps": "Mobil Uygulamalar",
        }
        sector_label = sector_labels.get(sector, sector)
        evidence_ids = [str(it["id"]) for it in raw_items[:4] if it.get("id")]

        insight = InsightLLMOutput(
            title=f"{sector_label} radarı ({source}): {anchor_title}",
            signal_type=signal_type,
            feature_summary=(
                f"{sector_label} ekosistemi için {len(raw_items)} adet platform/topluluk/yayın sinyali "
                f"derlendi. Öne çıkan başlıklar {impacted_str} ürün stratejileri açısından doğrudan referans oluşturuyor."
            ),
            target_metric=target_metric,
            sentiment_breakdown=SentimentBreakdown(
                dominant_sentiment="mixed",
                sentiment_score=0.58,
                top_complaints=["Platform politika değişiklikleri ve rekabet baskısının marjları sıkıştırma riski"],
                top_praises=["Yeni büyüme/monetizasyon pratiklerinin erken benimsenme fırsatı"],
            ),
            pm_takeaway=(
                f"{sector_label} dikeyindeki bu ekosistem sinyallerini kendi yol haritası ve {target_metric} "
                "deneylerimizle karşılaştırarak hızlı bir keşif/deney görevi tanımlayın."
            ),
            impact_score=4 if len(raw_items) >= 3 else 3,
            correlated_version=None,
            rating_delta=None,
            evidence_item_ids=evidence_ids,
        )
        return BatchAnalysisResponse(insights=[insight])

    def generate_weekly_digest(
        self, insights: list[dict[str, Any]], week_start: str, week_end: str
    ) -> WeeklyDigestLLMOutput:
        """Generate deterministic Turkish weekly PM digest from recent insights."""
        sorted_insights = sorted(
            insights,
            key=lambda x: (int(x.get("impact_score") or 0), str(x.get("created_at") or "")),
            reverse=True,
        )
        top_items = sorted_insights[:5]

        highlights: list[DigestHighlight] = []
        bullet_lines: list[str] = []
        for ins in top_items:
            slug = str(ins.get("company_slug") or "regulatory")
            name = str(ins.get("company_name") or "Regülasyon Radarı")
            headline = str(ins.get("title") or "Öne çıkan ürün sinyali")
            impact = max(1, min(5, int(ins.get("impact_score") or 3)))
            sig = ins.get("signal_type") or "market_move"
            takeaway = str(ins.get("pm_takeaway") or "")
            highlights.append(
                DigestHighlight(
                    company_slug=slug,
                    company_name=name,
                    headline=headline,
                    impact_score=impact,
                    signal_type=sig,
                    takeaway=takeaway,
                )
            )
            bullet_lines.append(
                f"- **[{name}] {headline}** (Etki: {impact}/5, Tip: `{sig}`): {takeaway}"
            )

        summary_markdown = (
            f"## Haftalık Rekabet İstihbaratı Özeti ({week_start} – {week_end})\n\n"
            f"Bu hafta toplam **{len(insights)}** adet ürün ve pazar içgörüsü sentezlendi. "
            "Öne çıkan en kritik sinyaller:\n\n"
            + ("\n".join(bullet_lines) if bullet_lines else "- Bu dönem için yeni içgörü bulunamadı.")
        )

        return WeeklyDigestLLMOutput(
            title=f"Haftalık PM Rekabet Özeti ({week_start} / {week_end})",
            summary_markdown=summary_markdown,
            highlights=highlights,
        )


def _should_use_mock(settings: WorkerSettings, dry_run: bool) -> bool:
    api_key = (settings.openrouter_api_key or "").strip()
    return dry_run or not api_key or api_key == "sk-or-v1-your-key"


def _to_insight_records(
    batch: BatchAnalysisResponse,
    *,
    company_id: str | None,
    items_by_id: dict[str, dict[str, Any]],
    model_used: str,
    force_signal_type: SignalType | None = None,
    force_target_metric: TargetMetric | None = None,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for ins in batch.insights:
        valid_ids, snippets = build_evidence_snippets(ins.evidence_item_ids, items_by_id)
        records.append(
            {
                "company_id": company_id,
                "title": ins.title,
                "signal_type": force_signal_type or ins.signal_type,
                "feature_summary": ins.feature_summary,
                "target_metric": force_target_metric or ins.target_metric,
                "sentiment_breakdown": ins.sentiment_breakdown.model_dump(),
                "pm_takeaway": ins.pm_takeaway,
                "impact_score": ins.impact_score,
                "correlated_version": ins.correlated_version,
                "rating_delta": ins.rating_delta,
                "evidence_item_ids": valid_ids,
                "evidence_snippets": snippets,
                "model_used": model_used,
            }
        )
    return records


def run_analysis(
    repo: Any,
    settings: WorkerSettings,
    company_slug: str | None = None,
    dry_run: bool = False,
) -> tuple[int, int, list[str]]:
    """Synthesize unprocessed raw_items into structured insights.

    Skips companies with 0 unprocessed items (0 LLM calls). Also processes
    unassigned regulatory items in a single batch when ``company_slug`` is None.
    Returns ``(insights_created, llm_requests_used, errors)``.
    """
    use_mock = _should_use_mock(settings, dry_run)
    mock_analyzer = MockAnalyzer()
    client = None if use_mock else OpenRouterClient(settings)

    insights_created = 0
    errors: list[str] = []

    if company_slug:
        company = repo.get_company_by_slug(company_slug)
        if not company:
            errors.append(f"Company not found: {company_slug}")
            return 0, 0, errors
        companies = [company]
    else:
        companies = repo.list_companies(enabled_only=True)

    budget_exhausted = False
    for company in companies:
        raw_items = repo.get_unprocessed_raw_items(company_id=company["id"])
        if not raw_items:
            continue

        items_by_id = {str(item["id"]): item for item in raw_items if item.get("id")}
        try:
            if client is None:
                batch_resp = mock_analyzer.analyze_company_batch(company, raw_items)
                model_used = mock_analyzer.model_name
            else:
                sys_prompt, user_prompt = build_company_batch_prompt(company, raw_items)
                batch_resp, model_used = client.generate_structured(
                    sys_prompt, user_prompt, BatchAnalysisResponse
                )

            records = _to_insight_records(
                batch_resp,
                company_id=str(company["id"]),
                items_by_id=items_by_id,
                model_used=model_used,
            )
            if records:
                inserted = repo.insert_insights(records)
                insights_created += len(inserted)
            repo.mark_raw_items_processed(list(items_by_id.keys()))
        except BudgetExceededError as exc:
            errors.append(str(exc))
            budget_exhausted = True
            break
        except Exception as exc:
            slug = company.get("slug") or company.get("id")
            errors.append(f"analyze:{slug}: {exc}")
            logger.exception("Analysis failed for company %s", slug)

    # Process unassigned regulatory and sector-radar items when running globally
    if company_slug is None and not budget_exhausted:
        unassigned_items = repo.get_unprocessed_raw_items(
            company_id=None, only_unassigned=True
        )
        reg_items = [
            it for it in unassigned_items if it.get("item_type") == "regulatory"
        ]
        sector_items_map: dict[str, list[dict[str, Any]]] = {}
        for it in unassigned_items:
            if it.get("item_type") == "regulatory":
                continue
            item_sector = str((it.get("metadata") or {}).get("sector") or "").strip()
            if item_sector not in ("fintech", "gaming", "mobile_apps"):
                item_sector = "fintech"
            sector_items_map.setdefault(item_sector, []).append(it)

        all_companies = (
            repo.list_companies(enabled_only=False)
            if (reg_items or sector_items_map)
            else []
        )

        if reg_items:
            reg_by_id = {str(item["id"]): item for item in reg_items if item.get("id")}
            try:
                if client is None:
                    batch_resp = mock_analyzer.analyze_regulatory_batch(
                        reg_items, all_companies
                    )
                    model_used = mock_analyzer.model_name
                else:
                    if client.requests_used >= client.max_requests:
                        raise BudgetExceededError(
                            f"LLM request budget exhausted ({client.requests_used}/{client.max_requests})"
                        )
                    sys_prompt, user_prompt = build_regulatory_prompt(
                        reg_items, all_companies
                    )
                    batch_resp, model_used = client.generate_structured(
                        sys_prompt, user_prompt, BatchAnalysisResponse
                    )

                records = _to_insight_records(
                    batch_resp,
                    company_id=None,
                    items_by_id=reg_by_id,
                    model_used=model_used,
                    force_signal_type="regulatory",
                    force_target_metric="Trust/Compliance",
                )
                if records:
                    inserted = repo.insert_insights(records)
                    insights_created += len(inserted)
                repo.mark_raw_items_processed(list(reg_by_id.keys()))
            except BudgetExceededError as exc:
                errors.append(str(exc))
                budget_exhausted = True
            except Exception as exc:
                errors.append(f"analyze:regulatory: {exc}")
                logger.exception("Analysis failed for regulatory items")

        if not budget_exhausted:
            for sector_key in ("fintech", "gaming", "mobile_apps"):
                sector_items = sector_items_map.get(sector_key) or []
                if not sector_items:
                    continue
                sector_by_id = {
                    str(item["id"]): item for item in sector_items if item.get("id")
                }
                try:
                    if client is None:
                        batch_resp = mock_analyzer.analyze_sector_radar_batch(
                            sector_key, sector_items, all_companies
                        )
                        model_used = mock_analyzer.model_name
                    else:
                        if client.requests_used >= client.max_requests:
                            raise BudgetExceededError(
                                f"LLM request budget exhausted ({client.requests_used}/{client.max_requests})"
                            )
                        sys_prompt, user_prompt = build_sector_radar_prompt(
                            sector_key, sector_items, all_companies
                        )
                        batch_resp, model_used = client.generate_structured(
                            sys_prompt, user_prompt, BatchAnalysisResponse
                        )

                    records = _to_insight_records(
                        batch_resp,
                        company_id=None,
                        items_by_id=sector_by_id,
                        model_used=model_used,
                    )
                    for rec in records:
                        for snippet in rec.get("evidence_snippets") or []:
                            if not snippet.get("sector"):
                                snippet["sector"] = sector_key

                    if records:
                        inserted = repo.insert_insights(records)
                        insights_created += len(inserted)
                    repo.mark_raw_items_processed(list(sector_by_id.keys()))
                except BudgetExceededError as exc:
                    errors.append(str(exc))
                    break
                except Exception as exc:
                    errors.append(f"analyze:sector_radar:{sector_key}: {exc}")
                    logger.exception(
                        "Analysis failed for sector radar %s", sector_key
                    )

    llm_requests_used = client.requests_used if client is not None else 0
    return insights_created, llm_requests_used, errors


__all__ = [
    "BudgetExceededError",
    "MockAnalyzer",
    "OpenRouterClient",
    "build_evidence_snippets",
    "extract_json_payload",
    "run_analysis",
]
