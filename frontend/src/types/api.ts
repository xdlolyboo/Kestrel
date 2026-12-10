export type Sector = 'fintech' | 'gaming' | 'mobile_apps';
export type Region = 'tr' | 'global';
export type BusinessModel = 'b2c' | 'b2b' | 'hybrid';

export type ItemType =
  | 'news'
  | 'release_note'
  | 'store_review'
  | 'blog_post'
  | 'page_diff'
  | 'youtube_video'
  | 'regulatory';

export type StoreType = 'play_store' | 'app_store';
export type PageType = 'blog' | 'pricing' | 'api_changelog' | 'regulatory';

export type SignalType =
  | 'feature_launch'
  | 'ux_friction'
  | 'monetization'
  | 'pricing_change'
  | 'regulatory'
  | 'liveops'
  | 'market_move';

export type TargetMetric =
  | 'Acquisition'
  | 'Activation'
  | 'Retention'
  | 'Monetization'
  | 'Engagement'
  | 'Trust/Compliance';

export type DominantSentiment = 'positive' | 'mixed' | 'negative';
export type DigestSector = 'all' | 'fintech' | 'gaming' | 'mobile_apps';
export type RunType = 'scrape_and_analyze' | 'weekly_digest' | 'validate';
export type RunStatus = 'running' | 'success' | 'partial' | 'failed';
export type DataSource = 'mock' | 'local' | 'supabase';

export interface HealthResponse {
  status: string;
  data_source: DataSource;
  version: string;
}

export interface SentimentBreakdown {
  dominant_sentiment: DominantSentiment;
  sentiment_score: number;
  top_complaints: string[];
  top_praises: string[];
}

export interface EvidenceSnippet {
  item_id: string;
  item_type: ItemType;
  source_name: string;
  title: string;
  excerpt: string;
  url: string;
  rating: number | null;
  published_at: string;
}

export interface InsightOut {
  id: string;
  company_id: string | null;
  company_slug: string | null;
  company_name: string;
  sector: Sector | null;
  region: Region | null;
  business_model: BusinessModel | null;
  title: string;
  signal_type: SignalType;
  feature_summary: string;
  target_metric: TargetMetric;
  sentiment_breakdown: SentimentBreakdown;
  pm_takeaway: string;
  impact_score: number;
  correlated_version: string | null;
  rating_delta: number | null;
  evidence_item_ids: string[];
  evidence_snippets: EvidenceSnippet[];
  model_used: string;
  created_at: string;
}

export interface FeedResponse {
  items: InsightOut[];
  total: number;
  limit: number;
  offset: number;
  data_source: DataSource;
}

export interface FeedQueryParams {
  sector?: Sector;
  region?: Region;
  company?: string;
  signal_type?: SignalType;
  target_metric?: TargetMetric;
  min_impact?: number;
  include_regulatory?: boolean;
  q?: string;
  limit?: number;
  offset?: number;
}

export interface CompanyAppConfig {
  name: string;
  play_store_id?: string | null;
  app_store_id?: string | null;
  country?: string;
  lang?: string;
}

export interface CompanyOut {
  id: string;
  slug: string;
  name: string;
  sector: Sector;
  region: Region;
  business_model: BusinessModel;
  enabled: boolean;
  apps: CompanyAppConfig[];
  latest_version: string | null;
  latest_rating: number | null;
  latest_chart_rank: number | null;
  insight_count: number;
}

export interface CompaniesResponse {
  items: CompanyOut[];
  total: number;
  data_source: DataSource;
}

export interface StoreSnapshotOut {
  id: string;
  company_id: string;
  app_identifier: string;
  app_name: string;
  store: StoreType;
  country: string;
  version: string;
  release_notes: string;
  avg_rating: number | null;
  rating_count: number | null;
  chart_name: string | null;
  chart_rank: number | null;
  captured_at: string;
}

export interface CompanySnapshotsResponse {
  company: CompanyOut;
  snapshots: StoreSnapshotOut[];
  recent_insights: InsightOut[];
  data_source: DataSource;
}

export interface DigestHighlight {
  company_slug: string | null;
  company_name: string;
  headline: string;
  impact_score: number;
  signal_type: SignalType;
  takeaway: string;
}

export interface WeeklyDigestOut {
  id: string;
  week_start: string;
  week_end: string;
  sector: DigestSector;
  title: string;
  summary_markdown: string;
  highlights: DigestHighlight[];
  insight_ids: string[];
  webhook_sent_at: string | null;
  created_at: string;
}

export interface DigestsResponse {
  items: WeeklyDigestOut[];
  total: number;
  data_source: DataSource;
}

export interface TopCompanyCount {
  slug: string | null;
  name: string;
  count: number;
}

export interface StatsSummaryResponse {
  total_insights: number;
  high_impact_count: number;
  anomaly_count: number;
  tracked_companies: number;
  enabled_companies: number;
  by_signal_type: Record<string, number>;
  by_target_metric: Record<string, number>;
  top_companies: TopCompanyCount[];
  data_source: DataSource;
}

export interface PipelineRunOut {
  id: string;
  run_type: RunType;
  status: RunStatus;
  started_at: string;
  finished_at: string | null;
  items_fetched: number;
  items_inserted: number;
  insights_created: number;
  llm_requests_used: number;
  source_stats: Record<string, number>;
  errors: Array<string | Record<string, unknown>>;
}

export interface PipelineHealthResponse {
  runs: PipelineRunOut[];
  data_source: DataSource;
}

export interface RawEvidenceOut {
  id: string;
  item_type: ItemType;
  source_name: string;
  title: string;
  content: string;
  url: string;
  published_at: string;
  rating: number | null;
  metadata: Record<string, unknown>;
}

export interface InsightDetailResponse {
  insight: InsightOut;
  raw_items: RawEvidenceOut[];
  data_source: DataSource;
}
