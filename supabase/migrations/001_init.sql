-- PM Competitive Intelligence Platform
-- Initial schema migration adhering to docs/contracts.md

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. companies
CREATE TABLE IF NOT EXISTS companies (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text UNIQUE NOT NULL,
    name text NOT NULL,
    sector text NOT NULL CHECK (sector IN ('fintech', 'gaming', 'mobile_apps')),
    region text NOT NULL CHECK (region IN ('tr', 'global')),
    business_model text NOT NULL CHECK (business_model IN ('b2c', 'b2b', 'hybrid')),
    enabled boolean NOT NULL DEFAULT true,
    config jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- updated_at trigger function for companies
CREATE OR REPLACE FUNCTION set_companies_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_companies_updated_at ON companies;
CREATE TRIGGER trg_companies_updated_at
BEFORE UPDATE ON companies
FOR EACH ROW
EXECUTE FUNCTION set_companies_updated_at();

-- 2. raw_items
CREATE TABLE IF NOT EXISTS raw_items (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id uuid REFERENCES companies(id) ON DELETE SET NULL,
    dedup_hash text UNIQUE NOT NULL,
    item_type text NOT NULL CHECK (
        item_type IN (
            'news',
            'release_note',
            'store_review',
            'blog_post',
            'page_diff',
            'youtube_video',
            'regulatory'
        )
    ),
    source_name text NOT NULL,
    title text NOT NULL,
    content text NOT NULL,
    url text NOT NULL DEFAULT '',
    published_at timestamptz NOT NULL,
    fetched_at timestamptz NOT NULL DEFAULT now(),
    processed_at timestamptz,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);

-- 3. store_snapshots
CREATE TABLE IF NOT EXISTS store_snapshots (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id uuid NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    app_identifier text NOT NULL,
    app_name text NOT NULL,
    store text NOT NULL CHECK (store IN ('play_store', 'app_store')),
    country text NOT NULL,
    version text NOT NULL DEFAULT '',
    release_notes text NOT NULL DEFAULT '',
    avg_rating numeric(3, 2),
    rating_count integer,
    chart_name text,
    chart_rank integer,
    captured_at timestamptz NOT NULL DEFAULT now()
);

-- 4. page_snapshots
CREATE TABLE IF NOT EXISTS page_snapshots (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id uuid REFERENCES companies(id) ON DELETE SET NULL,
    page_key text NOT NULL,
    page_url text NOT NULL,
    page_type text NOT NULL CHECK (page_type IN ('blog', 'pricing', 'api_changelog', 'regulatory')),
    content_hash text NOT NULL,
    content_markdown text NOT NULL,
    captured_at timestamptz NOT NULL DEFAULT now()
);

-- 5. insights
CREATE TABLE IF NOT EXISTS insights (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id uuid REFERENCES companies(id) ON DELETE SET NULL,
    title text NOT NULL,
    signal_type text NOT NULL CHECK (
        signal_type IN (
            'feature_launch',
            'ux_friction',
            'monetization',
            'pricing_change',
            'regulatory',
            'liveops',
            'market_move'
        )
    ),
    feature_summary text NOT NULL,
    target_metric text NOT NULL CHECK (
        target_metric IN (
            'Acquisition',
            'Activation',
            'Retention',
            'Monetization',
            'Engagement',
            'Trust/Compliance'
        )
    ),
    sentiment_breakdown jsonb NOT NULL,
    pm_takeaway text NOT NULL,
    impact_score smallint NOT NULL CHECK (impact_score BETWEEN 1 AND 5),
    correlated_version text,
    rating_delta numeric(3, 2),
    evidence_item_ids uuid[] NOT NULL DEFAULT '{}',
    evidence_snippets jsonb NOT NULL DEFAULT '[]'::jsonb,
    model_used text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- 6. weekly_digests
CREATE TABLE IF NOT EXISTS weekly_digests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    week_start date NOT NULL,
    week_end date NOT NULL,
    sector text NOT NULL CHECK (sector IN ('all', 'fintech', 'gaming', 'mobile_apps')),
    title text NOT NULL,
    summary_markdown text NOT NULL,
    highlights jsonb NOT NULL DEFAULT '[]'::jsonb,
    insight_ids uuid[] NOT NULL DEFAULT '{}',
    webhook_sent_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT weekly_digests_week_start_sector_key UNIQUE (week_start, sector)
);

-- 7. pipeline_runs
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    run_type text NOT NULL CHECK (run_type IN ('scrape_and_analyze', 'weekly_digest', 'validate')),
    status text NOT NULL CHECK (status IN ('running', 'success', 'partial', 'failed')),
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    items_fetched integer NOT NULL DEFAULT 0,
    items_inserted integer NOT NULL DEFAULT 0,
    insights_created integer NOT NULL DEFAULT 0,
    llm_requests_used integer NOT NULL DEFAULT 0,
    source_stats jsonb NOT NULL DEFAULT '{}'::jsonb,
    errors jsonb NOT NULL DEFAULT '[]'::jsonb
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_raw_items_company_processed
    ON raw_items (company_id, processed_at);

CREATE INDEX IF NOT EXISTS idx_raw_items_published_at
    ON raw_items (published_at DESC);

CREATE INDEX IF NOT EXISTS idx_insights_created_at
    ON insights (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_insights_company_created
    ON insights (company_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_insights_signal_impact
    ON insights (signal_type, impact_score DESC);

CREATE INDEX IF NOT EXISTS idx_store_snapshots_company_app_captured
    ON store_snapshots (company_id, app_identifier, captured_at DESC);

CREATE INDEX IF NOT EXISTS idx_page_snapshots_key_captured
    ON page_snapshots (page_key, captured_at DESC);

-- Row Level Security (RLS)
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE raw_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE store_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE page_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE insights ENABLE ROW LEVEL SECURITY;
ALTER TABLE weekly_digests ENABLE ROW LEVEL SECURITY;
ALTER TABLE pipeline_runs ENABLE ROW LEVEL SECURITY;

-- Public read policies (anon & authenticated) for dashboard tables
CREATE POLICY "Allow anon and authenticated select on companies"
    ON companies FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "Allow anon and authenticated select on insights"
    ON insights FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "Allow anon and authenticated select on store_snapshots"
    ON store_snapshots FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "Allow anon and authenticated select on weekly_digests"
    ON weekly_digests FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "Allow anon and authenticated select on pipeline_runs"
    ON pipeline_runs FOR SELECT TO anon, authenticated USING (true);

-- Full service_role access across all 7 tables
CREATE POLICY "Allow service_role full access on companies"
    ON companies FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "Allow service_role full access on raw_items"
    ON raw_items FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "Allow service_role full access on store_snapshots"
    ON store_snapshots FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "Allow service_role full access on page_snapshots"
    ON page_snapshots FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "Allow service_role full access on insights"
    ON insights FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "Allow service_role full access on weekly_digests"
    ON weekly_digests FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "Allow service_role full access on pipeline_runs"
    ON pipeline_runs FOR ALL TO service_role USING (true) WITH CHECK (true);
