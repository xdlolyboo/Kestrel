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
import { KestrelLogo } from './components/KestrelLogo';
import { NewsroomFeed } from './components/NewsroomFeed';
import { Sidebar, type ActiveTab } from './components/Sidebar';
import {
  fetchCompanies,
  fetchFeed,
  fetchHealth,
  fetchStatsSummary,
  peekFeedCache,
  peekStatsSummaryCache,
  prefetchSector,
} from './lib/api';
import type { SectorFilter } from './lib/labels';
import type {
  CompanyOut,
  DataSource,
  FeedQueryParams,
  InsightOut,
  Sector,
  SignalType,
  StatsSummaryResponse,
} from './types/api';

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

const DEFAULT_LIMIT = 40;
const STATS_DAYS = 30;
const SECTOR_STORAGE_KEY = 'kestrel-sector-v2';
const PREFETCH_SECTORS: Array<Sector | undefined> = [
  undefined,
  'fintech',
  'gaming',
  'mobile_apps',
];

const INITIAL_FILTERS: FeedQueryParams = {
  limit: DEFAULT_LIMIT,
  offset: 0,
};

function toApiSector(sector: SectorFilter): Sector | undefined {
  return sector === 'all' ? undefined : sector;
}

function buildDefaultFeedParams(sector: SectorFilter): FeedQueryParams {
  return {
    limit: DEFAULT_LIMIT,
    offset: 0,
    sector: toApiSector(sector),
    include_regulatory: sector === 'all' || sector === 'fintech',
  };
}

function buildFeedRequestParams(
  sector: SectorFilter,
  filters: FeedQueryParams,
): FeedQueryParams {
  return {
    ...filters,
    sector: toApiSector(sector),
    include_regulatory: sector === 'all' || sector === 'fintech',
    region: filters.region,
  };
}

function readInitialSector(): SectorFilter {
  try {
    const saved = window.localStorage.getItem(SECTOR_STORAGE_KEY);
    if (
      saved === 'all' ||
      saved === 'fintech' ||
      saved === 'gaming' ||
      saved === 'mobile_apps'
    ) {
      return saved;
    }
  } catch {
    // Ignore storage access errors
  }
  return 'all';
}

export function App() {
  const [activeSector, setActiveSector] = useState<SectorFilter>(readInitialSector);
  const [activeTab, setActiveTab] = useState<ActiveTab>('feed');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [dataSource, setDataSource] = useState<DataSource | null>(
    () =>
      peekFeedCache(buildDefaultFeedParams(activeSector))?.data.data_source ??
      peekStatsSummaryCache(STATS_DAYS, toApiSector(activeSector))?.data
        .data_source ??
      null,
  );
  const [mockBannerDismissed, setMockBannerDismissed] = useState(false);

  const [stats, setStats] = useState<StatsSummaryResponse | null>(
    () =>
      peekStatsSummaryCache(STATS_DAYS, toApiSector(activeSector))?.data ?? null,
  );
  const [statsLoading, setStatsLoading] = useState(
    () => !peekStatsSummaryCache(STATS_DAYS, toApiSector(activeSector)),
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
        // Watchlist degrades cleanly to empty list
      });

    return () => controller.abort();
  }, []);

  // Load 30-day sector-scoped KPI stats whenever activeSector changes
  useEffect(() => {
    const apiSector = toApiSector(activeSector);
    const cached = peekStatsSummaryCache(STATS_DAYS, apiSector);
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

    fetchStatsSummary(STATS_DAYS, apiSector, controller.signal)
      .then((res) => {
        setStats(res);
        setDataSource(res.data_source);
      })
      .catch(() => {
        // Non-fatal
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setStatsLoading(false);
        }
      });

    return () => controller.abort();
  }, [activeSector]);

  // Load feed scoped to activeSector (or all sectors in Ana Akış)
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

  // Idle background prefetch for sibling sectors after initial render
  useEffect(() => {
    if (hasScheduledIdlePrefetchRef.current) return;
    if (feedLoading || statsLoading) return;

    const currentApiSector = toApiSector(activeSector);
    const otherSectors = PREFETCH_SECTORS.filter((s) => s !== currentApiSector);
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
    (sector: SectorFilter) => {
      const nextFilters: FeedQueryParams = {
        ...filters,
        company: undefined,
        region: undefined,
        signal_type: undefined,
        offset: 0,
      };
      const apiSector = toApiSector(sector);
      const nextFeedParams = buildFeedRequestParams(sector, nextFilters);
      const cachedStats = peekStatsSummaryCache(STATS_DAYS, apiSector);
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
    [filters],
  );

  const handleSelectCompany = useCallback((slug?: string) => {
    setActiveTab('feed');
    setFilters((prev) => ({
      ...prev,
      company: slug,
      signal_type:
        slug && prev.signal_type === 'regulatory' ? undefined : prev.signal_type,
      offset: 0,
    }));
  }, []);

  const handleSelectRegulatoryRadar = useCallback(() => {
    setActiveTab('feed');
    setActiveSector((prev) => (prev === 'all' || prev === 'fintech' ? prev : 'fintech'));
    setFilters((prev) => ({
      ...prev,
      company: undefined,
      signal_type: prev.signal_type === 'regulatory' ? undefined : 'regulatory',
      offset: 0,
    }));
  }, []);

  const handleSelectSignalType = useCallback((signalType?: SignalType) => {
    setActiveTab('feed');
    setFilters((prev) => ({
      ...prev,
      signal_type: prev.signal_type === signalType ? undefined : signalType,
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
    <div className="flex min-h-screen flex-col bg-[#F7F5F0] text-[#141413]">
      <Header
        activeSector={activeSector}
        onSelectSector={handleSelectSector}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        selectedCompany={filters.company}
        selectedSignalType={filters.signal_type}
        onSelectCompany={handleSelectCompany}
        onSelectRegulatoryRadar={handleSelectRegulatoryRadar}
        companies={companies}
        stats={stats}
        searchQuery={filters.q ?? ''}
        onSearchChange={handleSearchChange}
        criticalOnly={criticalOnly}
        onToggleCritical={handleToggleCritical}
        dataSource={dataSource}
        onOpenMobileMenu={() => setMobileMenuOpen(true)}
      />

      <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 pb-12 sm:px-6 lg:px-8">
        {/* Dismissible Preview-Mode Notice */}
        {dataSource === 'mock' && !mockBannerDismissed && (
          <aside
            aria-label="Önizleme modu kurulum bilgisi"
            className="takeaway-note mt-4 flex items-start justify-between gap-3 rounded-[4px] px-4 py-3 text-xs"
          >
            <div className="flex min-w-0 items-start gap-2.5">
              <Terminal
                className="mt-0.5 h-4 w-4 shrink-0 text-[#B45309]"
                aria-hidden="true"
              />
              <div className="min-w-0 space-y-1">
                <p className="font-bold text-[#141413]">
                  Önizleme Modu aktif — örnek istihbarat seti görüntüleniyor.
                </p>
                <p className="text-[#3A3833]">
                  Canlı mağaza yorumları ve OpenRouter sentezi için{' '}
                  <code className="rounded bg-[#EFECE4] px-1.5 py-0.5 font-mono-tabular text-[11px] text-[#141413]">
                    OPENROUTER_API_KEY
                  </code>{' '}
                  ile worker pipeline’ını çalıştırabilirsiniz.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setMockBannerDismissed(true)}
              aria-label="Önizleme uyarısını kapat"
              className="shrink-0 rounded p-1 text-[#78736A] hover:bg-[#EFECE4] hover:text-[#141413]"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </aside>
        )}

        {activeTab === 'feed' && (
          <>
            <FilterBar
              activeSector={activeSector}
              filters={filters}
              companies={companies}
              stats={stats}
              totalResults={feedTotal}
              loading={feedLoading}
              onChange={handleFilterChange}
              onReset={handleResetFilters}
            />

            <div className="mt-6 flex flex-col gap-7 lg:flex-row lg:items-start">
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

              <div className="min-w-0 flex-1">
                {feedLoading && feedItems.length === 0 && (
                  <NewsroomSkeleton />
                )}

                {feedError && !feedLoading && (
                  <div
                    role="alert"
                    className="takeaway-note-crimson flex flex-wrap items-center justify-between gap-3 rounded-[4px] p-4 text-sm text-[#141413]"
                  >
                    <div className="flex items-start gap-3">
                      <AlertCircle
                        className="mt-0.5 h-5 w-5 shrink-0 text-[#B91C1C]"
                        aria-hidden="true"
                      />
                      <div>
                        <p className="font-bold">Akış yüklenemedi</p>
                        <p className="mt-0.5 text-xs text-[#5C5851]">{feedError}</p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setFeedRetryNonce((n) => n + 1)}
                      className="rounded-[3px] border border-[#141413] bg-[#141413] px-3.5 py-1.5 text-xs font-bold text-[#FAF8F4] hover:bg-[#B91C1C] hover:border-[#B91C1C]"
                    >
                      Tekrar Dene
                    </button>
                  </div>
                )}

                {!feedLoading && !feedError && feedItems.length === 0 && (
                  <div className="flex flex-col items-center justify-center rounded-[4px] border border-[#E4DFD4] bg-white px-6 py-16 text-center">
                    <div className="flex h-12 w-12 items-center justify-center rounded-full border border-[#E4DFD4] bg-[#F7F5F0] text-[#78736A]">
                      <Inbox className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <h2 className="mt-3 font-display text-lg font-bold text-[#141413]">
                      Eşleşen istihbarat sinyali bulunamadı
                    </h2>
                    <p className="mt-1 max-w-md text-xs leading-relaxed text-[#5C5851]">
                      Seçili filtre kriterlerine uyan bir ürün veya regülasyon kaydı yok. Filtreleri sıfırlayarak tüm yayın akışına dönebilirsiniz.
                    </p>
                    <button
                      type="button"
                      onClick={handleResetFilters}
                      className="mt-4 rounded-[3px] bg-[#141413] px-4 py-2 text-xs font-bold text-[#FAF8F4] transition-colors hover:bg-[#B91C1C]"
                    >
                      Filtreleri Sıfırla
                    </button>
                  </div>
                )}

                {feedItems.length > 0 && (
                  <>
                    <NewsroomFeed
                      items={feedItems}
                      total={feedTotal}
                      activeSector={activeSector}
                      filters={filters}
                      companies={companies}
                      stats={stats}
                      loading={feedLoading}
                      onSelectSignalType={handleSelectSignalType}
                      onOpenCompany={setSelectedCompanySlug}
                      onOpenDetail={setSelectedInsight}
                    />

                    {feedTotal > currentLimit && (
                      <nav
                        aria-label="Sayfalama"
                        className="mt-8 flex items-center justify-between border-t border-[#CFC8BA] pt-4 text-xs text-[#5C5851]"
                      >
                        <span className="font-mono-tabular font-semibold">
                          Sayfa {currentPage} / {totalPages} (Toplam {feedTotal} haber)
                        </span>
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            disabled={currentOffset === 0 || feedLoading}
                            onClick={() =>
                              setFilters((prev) => ({
                                ...prev,
                                offset: Math.max(
                                  0,
                                  (prev.offset ?? 0) - currentLimit,
                                ),
                              }))
                            }
                            className="inline-flex items-center gap-1 rounded-[3px] border border-[#D8D2C5] bg-white px-3 py-1.5 font-bold text-[#141413] transition-colors hover:border-[#141413] disabled:cursor-not-allowed disabled:opacity-45"
                          >
                            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Önceki</span>
                          </button>
                          <button
                            type="button"
                            disabled={
                              currentOffset + currentLimit >= feedTotal ||
                              feedLoading
                            }
                            onClick={() =>
                              setFilters((prev) => ({
                                ...prev,
                                offset: (prev.offset ?? 0) + currentLimit,
                              }))
                            }
                            className="inline-flex items-center gap-1 rounded-[3px] border border-[#D8D2C5] bg-white px-3 py-1.5 font-bold text-[#141413] transition-colors hover:border-[#141413] disabled:cursor-not-allowed disabled:opacity-45"
                          >
                            <span>Sonraki</span>
                            <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                          </button>
                        </div>
                      </nav>
                    )}
                  </>
                )}
              </div>
            </div>
          </>
        )}

        {activeTab !== 'feed' && (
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
            desktopHidden
          />
        )}

        {activeTab === 'digests' && (
          <div className="mt-6">
            <Suspense
              fallback={
                <div className="space-y-5">
                  <div className="h-24 animate-pulse rounded-[4px] border border-[#E4DFD4] bg-white" />
                  <div className="h-64 animate-pulse rounded-[4px] border border-[#E4DFD4] bg-white" />
                </div>
              }
            >
              <DigestsView
                activeSector={activeSector}
                onOpenCompany={setSelectedCompanySlug}
                onDataSource={handleDataSource}
              />
            </Suspense>
          </div>
        )}

        {activeTab === 'pipeline' && (
          <div className="mt-6">
            <Suspense
              fallback={
                <div className="space-y-5">
                  <div className="h-24 animate-pulse rounded-[4px] border border-[#E4DFD4] bg-white" />
                  <div className="h-64 animate-pulse rounded-[4px] border border-[#E4DFD4] bg-white" />
                </div>
              }
            >
              <PipelineHealthView onDataSource={handleDataSource} />
            </Suspense>
          </div>
        )}
      </main>

      {/* Clean Editorial Colophon Footer */}
      <footer className="border-t border-[#CFC8BA] bg-[#EFECE4] py-6 text-xs text-[#5C5851]">
        <div className="mx-auto flex max-w-[1440px] flex-col items-start justify-between gap-3 px-4 sm:flex-row sm:items-center sm:px-6 lg:px-8">
          <div className="flex items-center gap-2.5">
            <KestrelLogo className="h-6 w-6" />
            <span className="font-display font-extrabold text-[#141413]">
              Kestrel İstihbarat
            </span>
            <span className="text-[#CFC8BA]" aria-hidden="true">
              ·
            </span>
            <span>
              Fintech, Mobil Oyun ve Mobil Uygulama Rekabet Sinyalleri
            </span>
          </div>
          <p className="font-mono-tabular text-[11px] text-[#78736A]">
            App Store · Google Play · RSS · Sayfa Diff · BDDK/TCMB
          </p>
        </div>
      </footer>

      {selectedInsight && (
        <Suspense fallback={null}>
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
        <Suspense fallback={null}>
          <CompanyDrawer
            slug={selectedCompanySlug}
            onClose={() => setSelectedCompanySlug(null)}
            onOpenInsight={(item) => {
              setSelectedCompanySlug(null);
              setSelectedInsight(item);
            }}
          />
        </Suspense>
      )}
    </div>
  );
}

function NewsroomSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-8 xl:grid-cols-12">
      <div className="space-y-6 xl:col-span-8">
        <div className="grid grid-cols-1 gap-6 md:grid-cols-12">
          <div className="space-y-3 md:col-span-6">
            <div className="h-4 w-36 animate-pulse rounded bg-[#E4DFD4]" />
            <div className="h-10 w-full animate-pulse rounded bg-[#E4DFD4]" />
            <div className="h-10 w-4/5 animate-pulse rounded bg-[#E4DFD4]" />
            <div className="h-20 w-full animate-pulse rounded bg-[#EAE5DA]" />
            <div className="h-9 w-40 animate-pulse rounded bg-[#E4DFD4]" />
          </div>
          <div className="aspect-[4/3] animate-pulse rounded-[4px] bg-[#E4DFD4] md:col-span-6" />
        </div>
        <div className="grid grid-cols-1 gap-5 border-t border-[#E4DFD4] pt-6 md:grid-cols-2">
          <div className="h-28 animate-pulse rounded-[4px] bg-white" />
          <div className="h-28 animate-pulse rounded-[4px] bg-white" />
        </div>
      </div>
      <div className="space-y-4 border-l border-[#E4DFD4] pl-0 xl:col-span-4 xl:pl-6">
        {[0, 1, 2, 3, 4].map((idx) => (
          <div key={idx} className="h-16 animate-pulse rounded bg-white" />
        ))}
      </div>
    </div>
  );
}
