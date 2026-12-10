import { Suspense, lazy, useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  Inbox,
  Terminal,
  X,
} from 'lucide-react';
import { FilterBar } from './components/FilterBar';
import { Header } from './components/Header';
import { InsightCard } from './components/InsightCard';
import { Sidebar, type ActiveTab } from './components/Sidebar';
import { StatsRibbon } from './components/StatsRibbon';
import {
  fetchCompanies,
  fetchFeed,
  fetchHealth,
  fetchStatsSummary,
  peekFeedCache,
  peekStatsSummaryCache,
  prefetchSector,
} from './lib/api';

const CompanyDrawer = lazy(() =>
  import('./components/CompanyDrawer').then((m) => ({
    default: m.CompanyDrawer,
  })),
);
const InsightDetailDrawer = lazy(() =>
  import('./components/InsightDetailDrawer').then((m) => ({
    default: m.InsightDetailDrawer,
  })),
);
const DigestsView = lazy(() =>
  import('./components/DigestsView').then((m) => ({
    default: m.DigestsView,
  })),
);
const PipelineHealthView = lazy(() =>
  import('./components/PipelineHealthView').then((m) => ({
    default: m.PipelineHealthView,
  })),
);
import type {
  CompanyOut,
  DataSource,
  FeedQueryParams,
  InsightOut,
  Sector,
  SignalType,
  StatsSummaryResponse,
} from './types/api';

const DEFAULT_LIMIT = 40;
const SECTOR_STORAGE_KEY = 'kestrel-sector';
const LEGACY_SECTOR_STORAGE_KEY = 'pm-radar-sector';
const ALL_SECTORS: Sector[] = ['fintech', 'gaming', 'mobile_apps'];

const INITIAL_FILTERS: FeedQueryParams = {
  limit: DEFAULT_LIMIT,
  offset: 0,
};

function buildDefaultFeedParams(sector: Sector): FeedQueryParams {
  return {
    limit: DEFAULT_LIMIT,
    offset: 0,
    sector,
    include_regulatory: sector === 'fintech',
  };
}

function buildFeedRequestParams(
  sector: Sector,
  filters: FeedQueryParams,
): FeedQueryParams {
  return {
    ...filters,
    sector,
    include_regulatory: sector === 'fintech',
    region: filters.region,
  };
}

function readInitialSector(): Sector {
  try {
    const saved =
      window.localStorage.getItem(SECTOR_STORAGE_KEY) ??
      window.localStorage.getItem(LEGACY_SECTOR_STORAGE_KEY);
    if (saved === 'fintech' || saved === 'gaming' || saved === 'mobile_apps') {
      return saved;
    }
  } catch {
    // Ignore storage access errors
  }
  return 'fintech';
}

export function App() {
  const [activeSector, setActiveSector] = useState<Sector>(readInitialSector);
  const [activeTab, setActiveTab] = useState<ActiveTab>('feed');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [dataSource, setDataSource] = useState<DataSource | null>(
    () =>
      peekFeedCache(buildDefaultFeedParams(activeSector))?.data.data_source ??
      peekStatsSummaryCache(7, activeSector)?.data.data_source ??
      null,
  );
  const [mockBannerDismissed, setMockBannerDismissed] = useState(false);

  const [stats, setStats] = useState<StatsSummaryResponse | null>(
    () => peekStatsSummaryCache(7, activeSector)?.data ?? null,
  );
  const [statsLoading, setStatsLoading] = useState(
    () => !peekStatsSummaryCache(7, activeSector),
  );

  const [companies, setCompanies] = useState<CompanyOut[]>([]);
  const [filters, setFilters] = useState<FeedQueryParams>(INITIAL_FILTERS);

  const [feedItems, setFeedItems] = useState<InsightOut[]>(
    () => peekFeedCache(buildDefaultFeedParams(activeSector))?.data.items ?? [],
  );
  const [feedTotal, setFeedTotal] = useState(
    () => peekFeedCache(buildDefaultFeedParams(activeSector))?.data.total ?? 0,
  );
  const [feedLoading, setFeedLoading] = useState(
    () => !peekFeedCache(buildDefaultFeedParams(activeSector)),
  );
  const [feedError, setFeedError] = useState<string | null>(null);
  const [feedRetryNonce, setFeedRetryNonce] = useState(0);

  const [selectedCompanySlug, setSelectedCompanySlug] = useState<string | null>(
    null,
  );
  const [selectedInsight, setSelectedInsight] = useState<InsightOut | null>(
    null,
  );
  const hasScheduledIdlePrefetchRef = useRef(false);

  // Persist active sector strictly in localStorage ('kestrel-sector')
  useEffect(() => {
    try {
      window.localStorage.setItem(SECTOR_STORAGE_KEY, activeSector);
    } catch {
      // Ignore storage access errors
    }
  }, [activeSector]);

  const handleDataSource = useCallback((source: DataSource) => {
    setDataSource(source);
  }, []);

  // Load initial health & all tracked companies
  useEffect(() => {
    const controller = new AbortController();

    fetchHealth(controller.signal)
      .then((res) => setDataSource(res.data_source))
      .catch(() => {
        // Other endpoints also supply data_source
      });

    fetchCompanies(undefined, controller.signal)
      .then((res) => {
        setCompanies(res.items);
      })
      .catch(() => {
        // Sidebar falls back cleanly to empty list
      });

    return () => controller.abort();
  }, []);

  // Load sector-scoped KPI stats & Signal Mix whenever activeSector changes
  useEffect(() => {
    const cached = peekStatsSummaryCache(7, activeSector);
    if (cached?.isFresh) {
      setStats(cached.data);
      setDataSource(cached.data.data_source);
      setStatsLoading(false);
      return;
    }

    const controller = new AbortController();
    if (!cached) {
      setStatsLoading(true);
    }

    fetchStatsSummary(7, activeSector, controller.signal)
      .then((res) => {
        setStats(res);
        setDataSource(res.data_source);
      })
      .catch(() => {
        // Non-fatal; ribbon handles null gracefully
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setStatsLoading(false);
        }
      });

    return () => controller.abort();
  }, [activeSector]);

  // Load feed strictly scoped to activeSector (plus regulatory radar for fintech)
  useEffect(() => {
    if (activeTab !== 'feed') return;

    const requestParams = buildFeedRequestParams(activeSector, filters);
    const cached = peekFeedCache(requestParams);

    if (cached) {
      setFeedItems(cached.data.items);
      setFeedTotal(cached.data.total);
      setDataSource(cached.data.data_source);
      setFeedError(null);
      setFeedLoading(false);
      if (cached.isFresh) {
        return;
      }
    } else {
      setFeedLoading(true);
      setFeedError(null);
    }

    const controller = new AbortController();

    fetchFeed(requestParams, controller.signal)
      .then((res) => {
        setFeedItems(res.items);
        setFeedTotal(res.total);
        setDataSource(res.data_source);
        setFeedError(null);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        if (!cached) {
          setFeedError(
            err instanceof Error
              ? err.message
              : 'İstihbarat akışı yüklenirken beklenmeyen bir hata oluştu.',
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setFeedLoading(false);
        }
      });

    return () => controller.abort();
  }, [activeTab, activeSector, filters, feedRetryNonce]);

  // Idle background prefetch for the other two sectors after initial load completes
  useEffect(() => {
    if (hasScheduledIdlePrefetchRef.current) return;
    if (feedLoading || statsLoading) return;

    const otherSectors = ALL_SECTORS.filter((s) => s !== activeSector);
    const runPrefetch = () => {
      hasScheduledIdlePrefetchRef.current = true;
      for (const sector of otherSectors) {
        prefetchSector(sector);
      }
    };

    if (typeof window.requestIdleCallback === 'function') {
      const idleId = window.requestIdleCallback(runPrefetch, { timeout: 1500 });
      return () => window.cancelIdleCallback(idleId);
    }

    const timerId = window.setTimeout(runPrefetch, 350);
    return () => window.clearTimeout(timerId);
  }, [activeSector, feedLoading, statsLoading]);

  const handleSelectSector = useCallback(
    (sector: Sector) => {
      if (sector === activeSector) return;

      const nextFilters: FeedQueryParams = {
        ...filters,
        company: undefined,
        region: undefined,
        signal_type: undefined,
        offset: 0,
      };
      const nextFeedParams = buildFeedRequestParams(sector, nextFilters);
      const cachedStats = peekStatsSummaryCache(7, sector);
      const cachedFeed = peekFeedCache(nextFeedParams);

      setActiveSector(sector);
      setFilters(nextFilters);

      if (cachedStats) {
        setStats(cachedStats.data);
        setStatsLoading(false);
        setDataSource(cachedStats.data.data_source);
      } else {
        setStats(null);
        setStatsLoading(true);
      }

      if (cachedFeed) {
        setFeedItems(cachedFeed.data.items);
        setFeedTotal(cachedFeed.data.total);
        setFeedLoading(false);
        setFeedError(null);
        setDataSource(cachedFeed.data.data_source);
      } else {
        setFeedItems([]);
        setFeedTotal(0);
        setFeedLoading(true);
        setFeedError(null);
      }
    },
    [activeSector, filters],
  );

  const handleSelectCompany = useCallback((slug?: string) => {
    setActiveTab('feed');
    setFilters((prev) => ({
      ...prev,
      company: slug,
      signal_type: slug && prev.signal_type === 'regulatory' ? undefined : prev.signal_type,
      offset: 0,
    }));
  }, []);

  const handleSelectRegulatoryRadar = useCallback(() => {
    setActiveTab('feed');
    setFilters((prev) => ({
      ...prev,
      company: undefined,
      signal_type: prev.signal_type === 'regulatory' ? undefined : 'regulatory',
      offset: 0,
    }));
  }, []);

  const handleSelectSignalType = useCallback((signalType?: SignalType) => {
    setFilters((prev) => ({
      ...prev,
      signal_type: signalType,
      offset: 0,
    }));
  }, []);

  const handleSearchChange = useCallback(
    (q: string) => {
      const normalized = q || undefined;
      if (normalized && activeTab !== 'feed') {
        setActiveTab('feed');
      }
      setFilters((prev) => {
        if (prev.q === normalized) return prev;
        return {
          ...prev,
          q: normalized,
          offset: 0,
        };
      });
    },
    [activeTab],
  );

  const criticalOnly = (filters.min_impact ?? 0) >= 4;

  const handleToggleCritical = useCallback(() => {
    setFilters((prev) => ({
      ...prev,
      min_impact: (prev.min_impact ?? 0) >= 4 ? undefined : 4,
      offset: 0,
    }));
  }, []);

  const handleFilterChange = useCallback((next: FeedQueryParams) => {
    setFilters(next);
  }, []);

  const handleResetFilters = useCallback(() => {
    setFilters(INITIAL_FILTERS);
  }, []);

  const currentLimit = filters.limit ?? DEFAULT_LIMIT;
  const currentOffset = filters.offset ?? 0;
  const currentPage = Math.floor(currentOffset / currentLimit) + 1;
  const totalPages = Math.max(1, Math.ceil(feedTotal / currentLimit));

  return (
    <div className="flex min-h-screen bg-[#111113] text-[#FAFAFA]">
      <Sidebar
        activeSector={activeSector}
        onSelectSector={handleSelectSector}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        companies={companies}
        selectedCompany={filters.company}
        selectedSignalType={filters.signal_type}
        onSelectCompany={handleSelectCompany}
        onSelectRegulatoryRadar={handleSelectRegulatoryRadar}
        onOpenCompanyDrawer={setSelectedCompanySlug}
        stats={stats}
        dataSource={dataSource}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          activeSector={activeSector}
          activeTab={activeTab}
          searchQuery={filters.q ?? ''}
          onSearchChange={handleSearchChange}
          criticalOnly={criticalOnly}
          onToggleCritical={handleToggleCritical}
          dataSource={dataSource}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
        />

        <main className="mx-auto w-full max-w-[1400px] flex-1 space-y-5 px-4 py-6 sm:px-6 lg:px-8">
          {/* Dismissible Carbon Mock Mode Quick-Start Banner */}
          {dataSource === 'mock' && !mockBannerDismissed && (
            <aside
              aria-label="Önizleme modu kurulum bilgisi"
              className="flex items-start justify-between gap-3 rounded-xl border border-[#242428] border-l-[3px] border-l-amber-500 bg-[#161618] px-4 py-3 text-xs"
            >
              <div className="flex min-w-0 items-start gap-3">
                <Terminal
                  className="mt-0.5 h-4 w-4 shrink-0 text-[#FBBF24]"
                  aria-hidden="true"
                />
                <div className="min-w-0 space-y-1.5">
                  <p className="font-semibold text-[#FAFAFA]">
                    Önizleme Modu aktif — örnek istihbarat seti görüntüleniyor.
                  </p>
                  <p className="leading-relaxed text-[#B4B4BC]">
                    Gerçek mağaza yorumları, sayfa diff’leri ve{' '}
                    <strong className="font-semibold text-[#FAFAFA]">
                      OpenRouter AI
                    </strong>{' '}
                    sentezi için{' '}
                    <code className="rounded border border-[#242428] bg-[#111114] px-1.5 py-0.5 font-mono text-[11px] text-[#FAFAFA]">
                      OPENROUTER_API_KEY
                    </code>{' '}
                    ile pipeline’ı çalıştırın:
                  </p>
                  <pre className="overflow-x-auto rounded-lg border border-[#242428] bg-[#111114] px-3 py-1.5 font-mono text-[11px] text-[#4ADE80]">
                    OPENROUTER_API_KEY=&quot;sk-or-...&quot; worker/.venv/bin/python -m worker.pipeline
                  </pre>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setMockBannerDismissed(true)}
                aria-label="Önizleme uyarısını kapat"
                className="shrink-0 rounded-lg p-1 text-[#71717A] transition-colors hover:bg-[#1C1C20] hover:text-[#FAFAFA]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </aside>
          )}

          {activeTab === 'feed' && (
            <>
              <StatsRibbon
                stats={stats}
                loading={statsLoading}
                activeSector={activeSector}
                selectedSignalType={filters.signal_type}
                onSelectSignalType={handleSelectSignalType}
              />

              <FilterBar
                activeSector={activeSector}
                filters={filters}
                companies={companies}
                totalResults={feedTotal}
                loading={feedLoading}
                onChange={handleFilterChange}
                onReset={handleResetFilters}
              />

              {feedLoading && feedItems.length === 0 && (
                <div className="space-y-4">
                  {[0, 1, 2].map((idx) => (
                    <div
                      key={idx}
                      className="h-60 animate-pulse rounded-xl border border-[#242428] bg-[#161618] p-5"
                    >
                      <div className="h-4 w-48 rounded bg-[#222227]" />
                      <div className="mt-4 h-5 w-3/4 rounded bg-[#222227]" />
                      <div className="mt-3 h-16 w-full rounded bg-[#111114]" />
                    </div>
                  ))}
                </div>
              )}

              {feedError && !feedLoading && (
                <div
                  role="alert"
                  className="callout-rose flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 text-sm text-[#FAFAFA]"
                >
                  <div className="flex items-start gap-3">
                    <AlertCircle
                      className="mt-0.5 h-5 w-5 shrink-0 text-[#FB7185]"
                      aria-hidden="true"
                    />
                    <div>
                      <p className="font-semibold">Akış yüklenemedi</p>
                      <p className="mt-0.5 text-xs text-[#B4B4BC]">{feedError}</p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setFeedRetryNonce((n) => n + 1)}
                    className="rounded-lg border border-[#32323A] bg-[#1C1C20] px-3 py-1.5 text-xs font-semibold text-[#FAFAFA] transition-colors hover:border-[#FB7185]/50"
                  >
                    Tekrar Dene
                  </button>
                </div>
              )}

              {!feedLoading && !feedError && feedItems.length === 0 && (
                <div className="flex flex-col items-center justify-center rounded-xl border border-[#242428] bg-[#161618] px-6 py-14 text-center">
                  <div className="flex h-12 w-12 items-center justify-center rounded-full border border-[#242428] bg-[#111114] text-[#71717A]">
                    <Inbox className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h2 className="mt-3 text-base font-bold text-[#FAFAFA]">
                    Eşleşen sinyal bulunamadı
                  </h2>
                  <p className="mt-1 max-w-md text-xs leading-relaxed text-[#71717A]">
                    Seçili filtre kriterlerine uyan bir ürün veya regülasyon sinyali yok. Filtreleri sıfırlayarak aktif dikeydeki tüm sinyalleri görüntüleyebilirsiniz.
                  </p>
                  <button
                    type="button"
                    onClick={handleResetFilters}
                    className="mt-4 rounded-lg border border-[#32323A] bg-[#1C1C20] px-4 py-2 text-xs font-semibold text-[#FAFAFA] transition-colors hover:border-[#4ADE80]/40"
                  >
                    Filtreleri Sıfırla
                  </button>
                </div>
              )}

              {feedItems.length > 0 && (
                <section
                  aria-label="Sinyal listesi"
                  className={`space-y-4 transition-opacity ${
                    feedLoading ? 'opacity-65' : 'opacity-100'
                  }`}
                >
                  {feedItems.map((insight) => (
                    <InsightCard
                      key={insight.id}
                      insight={insight}
                      onOpenCompany={setSelectedCompanySlug}
                      onOpenDetail={setSelectedInsight}
                    />
                  ))}

                  {feedTotal > currentLimit && (
                    <nav
                      aria-label="Sayfalama"
                      className="flex items-center justify-between rounded-xl border border-[#242428] bg-[#161618] px-4 py-3 text-xs text-[#B4B4BC]"
                    >
                      <span className="font-medium tabular-nums">
                        Sayfa {currentPage} / {totalPages} (Toplam {feedTotal})
                      </span>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          disabled={currentOffset === 0 || feedLoading}
                          onClick={() =>
                            setFilters((prev) => ({
                              ...prev,
                              offset: Math.max(0, (prev.offset ?? 0) - currentLimit),
                            }))
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-[#242428] bg-[#111114] px-3 py-1.5 font-semibold text-[#FAFAFA] transition-colors hover:border-[#32323A] disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>Önceki</span>
                        </button>
                        <button
                          type="button"
                          disabled={currentOffset + currentLimit >= feedTotal || feedLoading}
                          onClick={() =>
                            setFilters((prev) => ({
                              ...prev,
                              offset: (prev.offset ?? 0) + currentLimit,
                            }))
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-[#242428] bg-[#111114] px-3 py-1.5 font-semibold text-[#FAFAFA] transition-colors hover:border-[#32323A] disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          <span>Sonraki</span>
                          <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      </div>
                    </nav>
                  )}
                </section>
              )}
            </>
          )}

          {activeTab === 'digests' && (
            <Suspense
              fallback={
                <div className="space-y-5">
                  <div className="dot-grid-card h-24 animate-pulse rounded-xl border border-[#242428] p-5" />
                  <div className="h-64 animate-pulse rounded-xl border border-[#242428] bg-[#161618] p-5" />
                  <div className="h-64 animate-pulse rounded-xl border border-[#242428] bg-[#161618] p-5" />
                </div>
              }
            >
              <DigestsView
                activeSector={activeSector}
                onOpenCompany={setSelectedCompanySlug}
                onDataSource={handleDataSource}
              />
            </Suspense>
          )}

          {activeTab === 'pipeline' && (
            <Suspense
              fallback={
                <div className="space-y-5">
                  <div className="dot-grid-card h-24 animate-pulse rounded-xl border border-[#242428] p-5" />
                  <div className="h-64 animate-pulse rounded-xl border border-[#242428] bg-[#161618] p-5" />
                </div>
              }
            >
              <PipelineHealthView onDataSource={handleDataSource} />
            </Suspense>
          )}
        </main>
      </div>

      {selectedInsight && (
        <Suspense
          fallback={
            <div
              aria-hidden="true"
              className="fixed inset-y-0 right-0 z-50 w-full max-w-[46rem] border-l border-[#242428] bg-[#141416] p-5 shadow-2xl"
            >
              <div className="h-10 w-56 animate-pulse rounded-lg bg-[#222227]" />
              <div className="mt-6 space-y-4">
                <div className="h-28 animate-pulse rounded-xl border border-[#242428] bg-[#161618]" />
                <div className="h-44 animate-pulse rounded-xl border border-[#242428] bg-[#161618]" />
              </div>
            </div>
          }
        >
          <InsightDetailDrawer
            insight={selectedInsight}
            onClose={() => setSelectedInsight(null)}
            onOpenCompany={(slug) => {
              setSelectedInsight(null);
              setSelectedCompanySlug(slug);
            }}
          />
        </Suspense>
      )}

      {selectedCompanySlug && (
        <Suspense
          fallback={
            <div
              aria-hidden="true"
              className="fixed inset-y-0 right-0 z-50 w-full max-w-[600px] border-l border-[#242428] bg-[#141416] p-5 shadow-2xl"
            >
              <div className="h-10 w-48 animate-pulse rounded-lg bg-[#222227]" />
              <div className="mt-6 space-y-4">
                <div className="h-24 animate-pulse rounded-xl border border-[#242428] bg-[#161618]" />
                <div className="h-56 animate-pulse rounded-xl border border-[#242428] bg-[#161618]" />
              </div>
            </div>
          }
        >
          <CompanyDrawer
            slug={selectedCompanySlug}
            onClose={() => setSelectedCompanySlug(null)}
          />
        </Suspense>
      )}
    </div>
  );
}
