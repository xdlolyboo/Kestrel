import type {
  CompaniesResponse,
  CompanySnapshotsResponse,
  DigestSector,
  DigestsResponse,
  FeedQueryParams,
  FeedResponse,
  HealthResponse,
  InsightDetailResponse,
  PipelineHealthResponse,
  Region,
  Sector,
  StatsSummaryResponse,
} from '../types/api';

const RAW_BASE = import.meta.env.VITE_API_BASE_URL as string | undefined;
const API_BASE = (RAW_BASE && RAW_BASE.trim() ? RAW_BASE.trim() : '/api').replace(/\/+$/, '');

const MAX_CACHE_ENTRIES = 120;
const FEED_STALE_MS = 120_000;
const STATS_SUMMARY_STALE_MS = 120_000;
const HEALTH_STALE_MS = 120_000;
const COMPANIES_STALE_MS = 300_000;
const DIGESTS_STALE_MS = 300_000;
const COMPANY_SNAPSHOTS_STALE_MS = 300_000;
const PIPELINE_HEALTH_STALE_MS = 30_000;
const INSIGHT_DETAIL_STALE_MS = 300_000;

interface CacheEntry {
  data: unknown;
  storedAt: number;
}

interface RequestOptions {
  signal?: AbortSignal;
  staleTimeMs: number;
  forceRefresh?: boolean;
  cacheKey?: string;
}

const responseCache = new Map<string, CacheEntry>();
const inflightRequests = new Map<string, Promise<unknown>>();

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function buildSearchParams(
  params?: Record<string, string | number | boolean | undefined | null>,
): string {
  if (!params) return '';
  const searchParams = new URLSearchParams();

  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null) continue;
    if (typeof value === 'string' && value.trim() === '') continue;
    searchParams.set(key, String(value));
  }

  const query = searchParams.toString();
  return query ? `?${query}` : '';
}

function buildRequestUrl(
  path: string,
  params?: Record<string, string | number | boolean | undefined | null>,
): string {
  return `${API_BASE}${path}${buildSearchParams(params)}`;
}

function setCacheEntry(key: string, data: unknown): void {
  if (responseCache.has(key)) {
    responseCache.delete(key);
  }
  while (responseCache.size >= MAX_CACHE_ENTRIES) {
    const oldestKey = responseCache.keys().next().value;
    if (oldestKey === undefined) break;
    responseCache.delete(oldestKey);
  }
  responseCache.set(key, { data, storedAt: Date.now() });
}

function peekCacheEntry<T>(
  key: string,
  staleTimeMs: number,
): { data: T; isFresh: boolean } | null {
  const entry = responseCache.get(key);
  if (!entry) return null;
  return {
    data: entry.data as T,
    isFresh: Date.now() - entry.storedAt < staleTimeMs,
  };
}

function raceWithAbort<T>(promise: Promise<T>, signal?: AbortSignal): Promise<T> {
  if (!signal) return promise;
  if (signal.aborted) {
    return Promise.reject(new DOMException('Aborted', 'AbortError'));
  }

  return new Promise<T>((resolve, reject) => {
    const onAbort = () => {
      reject(new DOMException('Aborted', 'AbortError'));
    };

    signal.addEventListener('abort', onAbort, { once: true });
    promise.then(
      (value) => {
        signal.removeEventListener('abort', onAbort);
        resolve(value);
      },
      (error: unknown) => {
        signal.removeEventListener('abort', onAbort);
        reject(error);
      },
    );
  });
}

async function requestJson<T>(
  path: string,
  params?: Record<string, string | number | boolean | undefined | null>,
  options?: RequestOptions,
): Promise<T> {
  const signal = options?.signal;
  if (signal?.aborted) {
    throw new DOMException('Aborted', 'AbortError');
  }

  const staleTimeMs = options?.staleTimeMs ?? FEED_STALE_MS;
  const forceRefresh = options?.forceRefresh ?? false;
  const url = buildRequestUrl(path, params);
  const cacheKey = options?.cacheKey ?? url;

  if (!forceRefresh) {
    const cached = peekCacheEntry<T>(cacheKey, staleTimeMs);
    if (cached?.isFresh) {
      return cached.data;
    }
  }

  let inflight = inflightRequests.get(url) as Promise<T> | undefined;
  if (!inflight) {
    inflight = (async () => {
      const response = await fetch(url, {
        method: 'GET',
        headers: {
          Accept: 'application/json',
        },
      });

      if (!response.ok) {
        let detail = `İstek başarısız (${response.status})`;
        try {
          const body = (await response.json()) as { detail?: string };
          if (body?.detail) {
            detail = body.detail;
          }
        } catch {
          // Ignore non-JSON error body
        }
        throw new ApiError(response.status, detail);
      }

      const data = (await response.json()) as T;
      setCacheEntry(cacheKey, data);
      return data;
    })().finally(() => {
      inflightRequests.delete(url);
    });

    inflightRequests.set(url, inflight);
  }

  return raceWithAbort(inflight, signal);
}

export function normalizeFeedQueryParams(
  params?: FeedQueryParams,
): Record<string, string | number | boolean | undefined> | undefined {
  if (!params) return undefined;
  return {
    sector: params.sector,
    region: params.region,
    company: params.company,
    signal_type: params.signal_type,
    target_metric: params.target_metric,
    min_impact: params.min_impact,
    include_regulatory: params.include_regulatory ? true : undefined,
    q: params.q,
    limit: params.limit,
    offset: params.offset,
  };
}

function normalizeDigestsParams(params?: {
  sector?: DigestSector;
  limit?: number;
}): Record<string, string | number | boolean | undefined> | undefined {
  if (!params) return undefined;
  return {
    sector: params.sector,
    limit: params.limit,
  };
}

export function peekFeedCache(
  params?: FeedQueryParams,
): { data: FeedResponse; isFresh: boolean } | null {
  const url = buildRequestUrl('/feed', normalizeFeedQueryParams(params));
  return peekCacheEntry<FeedResponse>(url, FEED_STALE_MS);
}

export function peekStatsSummaryCache(
  days = 30,
  sector?: Sector,
): { data: StatsSummaryResponse; isFresh: boolean } | null {
  const url = buildRequestUrl('/stats/summary', { days, sector });
  return peekCacheEntry<StatsSummaryResponse>(url, STATS_SUMMARY_STALE_MS);
}

export function peekDigestsCache(params?: {
  sector?: DigestSector;
  limit?: number;
}): { data: DigestsResponse; isFresh: boolean } | null {
  const url = buildRequestUrl('/digests', normalizeDigestsParams(params));
  return peekCacheEntry<DigestsResponse>(url, DIGESTS_STALE_MS);
}

export function peekPipelineHealthCache(
  limit = 10,
): { data: PipelineHealthResponse; isFresh: boolean } | null {
  const url = buildRequestUrl('/pipeline/health', { limit });
  return peekCacheEntry<PipelineHealthResponse>(url, PIPELINE_HEALTH_STALE_MS);
}

export function peekInsightDetailCache(
  insightId: string,
): { data: InsightDetailResponse; isFresh: boolean } | null {
  const url = buildRequestUrl(`/insights/${encodeURIComponent(insightId)}`);
  return peekCacheEntry<InsightDetailResponse>(url, INSIGHT_DETAIL_STALE_MS);
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health', undefined, {
    signal,
    staleTimeMs: HEALTH_STALE_MS,
  });
}

export function fetchFeed(
  params?: FeedQueryParams,
  signal?: AbortSignal,
): Promise<FeedResponse> {
  return requestJson<FeedResponse>('/feed', normalizeFeedQueryParams(params), {
    signal,
    staleTimeMs: FEED_STALE_MS,
  });
}

export function fetchCompanies(
  params?: { sector?: Sector; region?: Region; enabled_only?: boolean },
  signal?: AbortSignal,
): Promise<CompaniesResponse> {
  return requestJson<CompaniesResponse>('/companies', params, {
    signal,
    staleTimeMs: COMPANIES_STALE_MS,
  });
}

export function fetchCompanySnapshots(
  slug: string,
  days = 30,
  signal?: AbortSignal,
): Promise<CompanySnapshotsResponse> {
  return requestJson<CompanySnapshotsResponse>(
    `/companies/${encodeURIComponent(slug)}/snapshots`,
    { days },
    {
      signal,
      staleTimeMs: COMPANY_SNAPSHOTS_STALE_MS,
    },
  );
}

export function fetchDigests(
  params?: { sector?: DigestSector; limit?: number },
  signal?: AbortSignal,
): Promise<DigestsResponse> {
  return requestJson<DigestsResponse>(
    '/digests',
    normalizeDigestsParams(params),
    {
      signal,
      staleTimeMs: DIGESTS_STALE_MS,
    },
  );
}

export function fetchStatsSummary(
  days = 30,
  sector?: Sector,
  signal?: AbortSignal,
): Promise<StatsSummaryResponse> {
  return requestJson<StatsSummaryResponse>(
    '/stats/summary',
    { days, sector },
    {
      signal,
      staleTimeMs: STATS_SUMMARY_STALE_MS,
    },
  );
}

export function fetchPipelineHealth(
  limit = 10,
  signal?: AbortSignal,
  forceRefresh = false,
): Promise<PipelineHealthResponse> {
  const baseUrl = buildRequestUrl('/pipeline/health', { limit });
  return requestJson<PipelineHealthResponse>(
    '/pipeline/health',
    forceRefresh ? { limit, refresh: true } : { limit },
    {
      signal,
      staleTimeMs: PIPELINE_HEALTH_STALE_MS,
      forceRefresh,
      cacheKey: baseUrl,
    },
  );
}

export function prefetchSector(sector?: Sector): void {
  fetchStatsSummary(30, sector).catch(() => {});
  fetchFeed({
    limit: 40,
    offset: 0,
    sector,
    include_regulatory: sector === 'fintech' || sector === undefined,
  }).catch(() => {});
}

export function prefetchDigests(sector: DigestSector): void {
  fetchDigests({ sector: sector === 'all' ? undefined : sector, limit: 12 }).catch(() => {});
}

export function prefetchCompanySnapshots(slug: string): void {
  fetchCompanySnapshots(slug, 30).catch(() => {});
}

export function fetchInsightDetail(
  insightId: string,
  signal?: AbortSignal,
): Promise<InsightDetailResponse> {
  return requestJson<InsightDetailResponse>(
    `/insights/${encodeURIComponent(insightId)}`,
    undefined,
    {
      signal,
      staleTimeMs: INSIGHT_DETAIL_STALE_MS,
    },
  );
}

export function prefetchInsightDetail(insightId: string): void {
  fetchInsightDetail(insightId).catch(() => {});
}
