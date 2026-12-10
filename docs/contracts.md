# PM Competitive Intelligence Platform — Shared Contracts

All modules (`supabase/`, `worker/`, `backend/`, `frontend/`) MUST adhere strictly to these schemas, enums, and endpoint signatures.

---

## 1. Canonical Enums

- `sector`: `"fintech" | "gaming"`
- `region`: `"tr" | "global"`
- `business_model`: `"b2c" | "b2b" | "hybrid"`
- `item_type`: `"news" | "release_note" | "store_review" | "blog_post" | "page_diff" | "youtube_video" | "regulatory"`
- `store`: `"play_store" | "app_store"`
- `page_type`: `"blog" | "pricing" | "api_changelog" | "regulatory"`
- `signal_type`: `"feature_launch" | "ux_friction" | "monetization" | "pricing_change" | "regulatory" | "liveops" | "market_move"`
- `target_metric`: `"Acquisition" | "Activation" | "Retention" | "Monetization" | "Engagement" | "Trust/Compliance"`
- `dominant_sentiment`: `"positive" | "mixed" | "negative"`
- `digest_sector`: `"all" | "fintech" | "gaming"`
- `run_type`: `"scrape_and_analyze" | "weekly_digest" | "validate"`
- `run_status`: `"running" | "success" | "partial" | "failed"`
- `data_source`: `"mock" | "local" | "supabase"`

---

## 2. Database Tables (Supabase PostgreSQL)

### `companies`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `slug` | `text` UNIQUE NOT NULL | e.g. `"midas"`, `"dream-games"` |
| `name` | `text` NOT NULL | Display name |
| `sector` | `text` NOT NULL | `sector` enum |
| `region` | `text` NOT NULL | `region` enum |
| `business_model` | `text` NOT NULL | `business_model` enum |
| `enabled` | `boolean` NOT NULL DEFAULT true | Active scraping/LLM toggle |
| `config` | `jsonb` NOT NULL DEFAULT `'{}'::jsonb` | `apps[]`, `rss_keywords`, `news_locale`, `blog_urls`, `monitored_pages`, `youtube_channels` |
| `created_at` | `timestamptz` NOT NULL DEFAULT now() | |
| `updated_at` | `timestamptz` NOT NULL DEFAULT now() | Auto-updated via trigger |

### `raw_items`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `company_id` | `uuid` NULLABLE FK -> `companies(id)` | NULL for cross-company `regulatory` items |
| `dedup_hash` | `text` UNIQUE NOT NULL | SHA-256 hex digest |
| `item_type` | `text` NOT NULL | `item_type` enum |
| `source_name` | `text` NOT NULL | e.g. `"Google News"`, `"App Store"`, `"BDDK"` |
| `title` | `text` NOT NULL | |
| `content` | `text` NOT NULL | |
| `url` | `text` NOT NULL DEFAULT `''` | |
| `published_at` | `timestamptz` NOT NULL | |
| `fetched_at` | `timestamptz` NOT NULL DEFAULT now() | |
| `processed_at` | `timestamptz` NULLABLE | Set once included in an analyzer batch |
| `metadata` | `jsonb` NOT NULL DEFAULT `'{}'::jsonb` | e.g. `rating`, `version`, `store`, `app_name`, `anomaly`, `rating_delta` |

### `store_snapshots`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `company_id` | `uuid` NOT NULL FK -> `companies(id)` | |
| `app_identifier` | `text` NOT NULL | Bundle ID or Apple numeric ID |
| `app_name` | `text` NOT NULL | |
| `store` | `text` NOT NULL | `"play_store" | "app_store"` |
| `country` | `text` NOT NULL | `"tr" | "us"` |
| `version` | `text` NOT NULL DEFAULT `''` | |
| `release_notes` | `text` NOT NULL DEFAULT `''` | |
| `avg_rating` | `numeric(3,2)` NULLABLE | |
| `rating_count` | `integer` NULLABLE | |
| `chart_name` | `text` NULLABLE | e.g. `"top-free"` |
| `chart_rank` | `integer` NULLABLE | 1..100 |
| `captured_at` | `timestamptz` NOT NULL DEFAULT now() | |

### `page_snapshots`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `company_id` | `uuid` NULLABLE FK -> `companies(id)` | |
| `page_key` | `text` NOT NULL | e.g. `"iyzico:pricing"`, `"bddk:duyurular"` |
| `page_url` | `text` NOT NULL | |
| `page_type` | `text` NOT NULL | `page_type` enum |
| `content_hash` | `text` NOT NULL | SHA-256 hex digest |
| `content_markdown` | `text` NOT NULL | |
| `captured_at` | `timestamptz` NOT NULL DEFAULT now() | |

### `insights`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `company_id` | `uuid` NULLABLE FK -> `companies(id)` | NULL for cross-company regulatory insights |
| `title` | `text` NOT NULL | Concise Turkish headline |
| `signal_type` | `text` NOT NULL | `signal_type` enum |
| `feature_summary` | `text` NOT NULL | What changed / launched |
| `target_metric` | `text` NOT NULL | `target_metric` enum |
| `sentiment_breakdown` | `jsonb` NOT NULL | `{dominant_sentiment, sentiment_score, top_complaints: string[], top_praises: string[]}` |
| `pm_takeaway` | `text` NOT NULL | 1-2 sentence actionable PM insight in Turkish |
| `impact_score` | `smallint` NOT NULL | `CHECK (impact_score BETWEEN 1 AND 5)` |
| `correlated_version` | `text` NULLABLE | e.g. `"v4.12.0"` |
| `rating_delta` | `numeric(3,2)` NULLABLE | e.g. `-0.30` |
| `evidence_item_ids` | `uuid[]` NOT NULL DEFAULT `'{}'` | Validated `raw_items.id` array |
| `evidence_snippets` | `jsonb` NOT NULL DEFAULT `'[]'::jsonb` | `[{item_id, item_type, source_name, title, excerpt, url, rating, published_at}]` |
| `model_used` | `text` NOT NULL | e.g. `"google/gemini-2.5-flash:free"` or `"mock-analyzer"` |
| `created_at` | `timestamptz` NOT NULL DEFAULT now() | |

### `weekly_digests`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `week_start` | `date` NOT NULL | |
| `week_end` | `date` NOT NULL | |
| `sector` | `text` NOT NULL | `digest_sector` enum |
| `title` | `text` NOT NULL | |
| `summary_markdown` | `text` NOT NULL | |
| `highlights` | `jsonb` NOT NULL DEFAULT `'[]'::jsonb` | `[{company_slug, company_name, headline, impact_score, signal_type, takeaway}]` |
| `insight_ids` | `uuid[]` NOT NULL DEFAULT `'{}'` | |
| `webhook_sent_at` | `timestamptz` NULLABLE | |
| `created_at` | `timestamptz` NOT NULL DEFAULT now() | |
| Constraint | `UNIQUE (week_start, sector)` | |

### `pipeline_runs`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | `uuid` PK | `gen_random_uuid()` |
| `run_type` | `text` NOT NULL | `run_type` enum |
| `status` | `text` NOT NULL | `run_status` enum |
| `started_at` | `timestamptz` NOT NULL DEFAULT now() | |
| `finished_at` | `timestamptz` NULLABLE | |
| `items_fetched` | `integer` NOT NULL DEFAULT 0 | |
| `items_inserted` | `integer` NOT NULL DEFAULT 0 | |
| `insights_created` | `integer` NOT NULL DEFAULT 0 | |
| `llm_requests_used` | `integer` NOT NULL DEFAULT 0 | |
| `source_stats` | `jsonb` NOT NULL DEFAULT `'{}'::jsonb` | Per-source counts |
| `errors` | `jsonb` NOT NULL DEFAULT `'[]'::jsonb` | List of error strings/objects |

---

## 3. REST API Contract (`/api/*`)

All responses include `"data_source": "mock" | "supabase"`.

### `GET /api/health`
Response `200`:
```json
{
  "status": "ok",
  "data_source": "mock",
  "version": "0.1.0"
}
```

### `GET /api/feed`
Query params:
- `sector?: "fintech" | "gaming"`
- `region?: "tr" | "global"`
- `company?: string` (company `slug`)
- `signal_type?: signal_type`
- `target_metric?: target_metric`
- `min_impact?: int` (`1..5`)
- `q?: string` (case-insensitive substring match across `title`, `feature_summary`, `pm_takeaway`, `company_name`)
- `limit: int = 20` (`1..100`)
- `offset: int = 0` (`>= 0`)

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "company_id": "uuid | null",
      "company_slug": "midas | null",
      "company_name": "Midas | Regülasyon Radarı",
      "sector": "fintech | gaming | null",
      "region": "tr | global | null",
      "business_model": "b2c | b2b | hybrid | null",
      "title": "string",
      "signal_type": "feature_launch",
      "feature_summary": "string",
      "target_metric": "Retention",
      "sentiment_breakdown": {
        "dominant_sentiment": "mixed",
        "sentiment_score": 0.42,
        "top_complaints": ["..."],
        "top_praises": ["..."]
      },
      "pm_takeaway": "string",
      "impact_score": 4,
      "correlated_version": "string | null",
      "rating_delta": -0.3,
      "evidence_item_ids": ["uuid"],
      "evidence_snippets": [
        {
          "item_id": "uuid",
          "item_type": "store_review",
          "source_name": "App Store",
          "title": "string",
          "excerpt": "string",
          "url": "string",
          "rating": 2,
          "published_at": "2026-12-02T10:00:00Z"
        }
      ],
      "model_used": "string",
      "created_at": "2026-12-03T08:00:00Z"
    }
  ],
  "total": 12,
  "limit": 20,
  "offset": 0,
  "data_source": "mock"
}
```

### `GET /api/companies`
Query params: `sector?`, `region?`, `enabled_only: bool = false`
Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "slug": "midas",
      "name": "Midas",
      "sector": "fintech",
      "region": "tr",
      "business_model": "b2c",
      "enabled": true,
      "apps": [
        {
          "name": "Midas",
          "play_store_id": "com.getmidas.app",
          "app_store_id": "1544031649",
          "country": "tr",
          "lang": "tr"
        }
      ],
      "latest_version": "3.14.0",
      "latest_rating": 4.5,
      "latest_chart_rank": 18,
      "insight_count": 3
    }
  ],
  "total": 16,
  "data_source": "mock"
}
```

### `GET /api/companies/{slug}/snapshots`
Query params: `days: int = 30` (`1..90`)
Response `200` (or `404` if `slug` unknown):
```json
{
  "company": { "...CompanyOut..." },
  "snapshots": [
    {
      "id": "uuid",
      "company_id": "uuid",
      "app_identifier": "1544031649",
      "app_name": "Midas",
      "store": "app_store",
      "country": "tr",
      "version": "3.14.0",
      "release_notes": "string",
      "avg_rating": 4.5,
      "rating_count": 48200,
      "chart_name": "top-free",
      "chart_rank": 18,
      "captured_at": "2026-12-03T06:00:00Z"
    }
  ],
  "recent_insights": ["...InsightOut[]..."],
  "data_source": "mock"
}
```

### `GET /api/digests`
Query params: `sector?: "all" | "fintech" | "gaming"`, `limit: int = 10`
Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "week_start": "2026-11-23",
      "week_end": "2026-11-29",
      "sector": "all",
      "title": "string",
      "summary_markdown": "string",
      "highlights": [
        {
          "company_slug": "midas",
          "company_name": "Midas",
          "headline": "string",
          "impact_score": 5,
          "signal_type": "feature_launch",
          "takeaway": "string"
        }
      ],
      "insight_ids": ["uuid"],
      "webhook_sent_at": "2026-11-30T05:00:00Z",
      "created_at": "2026-11-30T05:00:00Z"
    }
  ],
  "total": 2,
  "data_source": "mock"
}
```

### `GET /api/stats/summary`
Query params: `days: int = 7`
Response `200`:
```json
{
  "total_insights": 8,
  "high_impact_count": 5,
  "anomaly_count": 2,
  "tracked_companies": 16,
  "enabled_companies": 5,
  "by_signal_type": { "feature_launch": 3, "ux_friction": 2 },
  "by_target_metric": { "Retention": 3, "Monetization": 2 },
  "top_companies": [{ "slug": "midas", "name": "Midas", "count": 2 }],
  "data_source": "mock"
}
```

### `GET /api/pipeline/health`
Query params: `limit: int = 10`
Response `200`:
```json
{
  "runs": [
    {
      "id": "uuid",
      "run_type": "scrape_and_analyze",
      "status": "success",
      "started_at": "2026-12-03T06:00:00Z",
      "finished_at": "2026-12-03T06:02:14Z",
      "items_fetched": 64,
      "items_inserted": 19,
      "insights_created": 5,
      "llm_requests_used": 5,
      "source_stats": { "google_news": 24, "app_store": 18, "play_store": 16, "jina_diff": 6 },
      "errors": []
    }
  ],
  "data_source": "mock"
}
```
