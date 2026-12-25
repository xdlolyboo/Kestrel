import { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  ArrowUpRight,
  ChevronDown,
  ChevronUp,
  FileText,
  Radar,
  Scale,
  Star,
  X,
} from 'lucide-react';
import {
  prefetchCompanySnapshots,
  prefetchDigests,
  prefetchSector,
} from '../lib/api';
import { getCompanyBrandBadge, hashString } from '../lib/artwork';
import type { SectorFilter } from '../lib/labels';
import type {
  CompanyOut,
  DataSource,
  SignalType,
  StatsSummaryResponse,
} from '../types/api';

export type ActiveTab = 'feed' | 'digests' | 'pipeline';

interface SidebarProps {
  activeSector: SectorFilter;
  onSelectSector: (sector: SectorFilter) => void;
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  companies: CompanyOut[];
  selectedCompany?: string;
  selectedSignalType?: SignalType;
  onSelectCompany: (slug?: string) => void;
  onSelectRegulatoryRadar: () => void;
  onOpenCompanyDrawer: (slug: string) => void;
  stats: StatsSummaryResponse | null;
  dataSource: DataSource | null;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  desktopHidden?: boolean;
}

const SECTOR_ROWS: Array<{
  id: SectorFilter;
  label: string;
  subtitle: string;
}> = [
  { id: 'all', label: 'Ana Akış (Tümü)', subtitle: 'Tüm dikeyler' },
  { id: 'fintech', label: 'Fintech (TR & GL)', subtitle: 'Ödeme, yatırım, BDDK' },
  { id: 'gaming', label: 'Mobil Oyun', subtitle: 'LiveOps & mağaza' },
  { id: 'mobile_apps', label: 'Mobil Uygulama', subtitle: 'AI & abonelik' },
];

const NAV_VIEWS: Array<{ id: ActiveTab; label: string; icon: typeof Radar }> = [
  { id: 'feed', label: 'İstihbarat Akışı', icon: Radar },
  { id: 'digests', label: 'Haftalık Özetler', icon: FileText },
  { id: 'pipeline', label: 'Pipeline Sağlığı', icon: Activity },
];

export function Sidebar({
  activeSector,
  onSelectSector,
  activeTab,
  onSelectTab,
  companies,
  selectedCompany,
  selectedSignalType,
  onSelectCompany,
  onSelectRegulatoryRadar,
  onOpenCompanyDrawer,
  stats,
  mobileOpen,
  onCloseMobile,
  desktopHidden = false,
}: SidebarProps) {
  const [showAllCompanies, setShowAllCompanies] = useState(false);

  useEffect(() => {
    setShowAllCompanies(false);
  }, [activeSector]);

  useEffect(() => {
    if (!mobileOpen) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onCloseMobile();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [mobileOpen, onCloseMobile]);

  const scopedCompanies = useMemo(
    () =>
      companies
        .filter((company) =>
          activeSector === 'all' ? true : company.sector === activeSector,
        )
        .sort((a, b) => {
          if (b.insight_count !== a.insight_count) {
            return b.insight_count - a.insight_count;
          }
          if (a.enabled !== b.enabled) return a.enabled ? -1 : 1;
          return a.name.localeCompare(b.name, 'tr');
        }),
    [companies, activeSector],
  );

  const visibleLimit = 14;
  const displayedCompanies = showAllCompanies
    ? scopedCompanies
    : scopedCompanies.slice(0, visibleLimit);
  const hiddenCount = Math.max(0, scopedCompanies.length - displayedCompanies.length);

  const isRegulatoryActive =
    activeTab === 'feed' &&
    selectedSignalType === 'regulatory' &&
    !selectedCompany;

  const trackedCount = stats?.tracked_companies ?? scopedCompanies.length;
  const enabledCount =
    stats?.enabled_companies ??
    scopedCompanies.filter((company) => company.enabled).length;

  const renderRailContent = (isMobile: boolean) => (
    <div className="flex h-full flex-col text-[#141413]">
      {isMobile && (
        <div className="flex h-14 shrink-0 items-center justify-between border-b border-[#E4DFD4] bg-[#FAF8F4] px-4">
          <span className="font-display text-sm font-extrabold tracking-tight text-[#141413]">
            Kestrel Bölümler &amp; Rakipler
          </span>
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Menüyü kapat"
            className="rounded-md border border-[#D8D2C5] bg-white p-1.5 text-[#5C5851] hover:border-[#141413] hover:text-[#141413]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      )}

      <div
        className={`flex-1 space-y-6 ${
          isMobile ? 'overflow-y-auto px-4 py-4' : ''
        }`}
      >
        {/* Sectors Quick List (Mockup 3 SEKTÖRLER —) */}
        <section aria-label="Sektörler">
          <h2 className="section-rule-heading editorial-kicker text-[#5C5851]">
            Sektörler
          </h2>
          <ul className="mt-2.5 space-y-0.5">
            {SECTOR_ROWS.map((row) => {
              const isSelected =
                activeTab === 'feed' &&
                activeSector === row.id &&
                !isRegulatoryActive;
              return (
                <li key={row.id}>
                  <button
                    type="button"
                    aria-pressed={isSelected}
                    onMouseEnter={() =>
                      prefetchSector(row.id === 'all' ? undefined : row.id)
                    }
                    onFocus={() =>
                      prefetchSector(row.id === 'all' ? undefined : row.id)
                    }
                    onClick={() => {
                      onSelectTab('feed');
                      onSelectSector(row.id);
                      if (isMobile) onCloseMobile();
                    }}
                    className={`flex w-full items-center justify-between rounded-sm px-2 py-1.5 text-left transition-colors ${
                      isSelected
                        ? 'bg-[#EFECE4] font-bold text-[#141413]'
                        : 'text-[#5C5851] hover:bg-[#EFECE4]/60 hover:text-[#141413]'
                    }`}
                  >
                    <span className="flex items-center gap-2 text-[13px]">
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${
                          isSelected ? 'bg-[#B91C1C]' : 'bg-[#CFC8BA]'
                        }`}
                        aria-hidden="true"
                      />
                      <span>{row.label}</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </section>

        {/* Mobile-only View Links */}
        {isMobile && (
          <section aria-label="Görünümler" className="border-t border-[#E4DFD4] pt-4">
            <h2 className="section-rule-heading editorial-kicker text-[#5C5851]">
              Görünümler
            </h2>
            <div className="mt-2 space-y-1">
              {NAV_VIEWS.map(({ id, label, icon: Icon }) => {
                const isActive = activeTab === id;
                return (
                  <button
                    key={id}
                    type="button"
                    onMouseEnter={
                      id === 'digests'
                        ? () => prefetchDigests(activeSector)
                        : undefined
                    }
                    onClick={() => {
                      onSelectTab(id);
                      onCloseMobile();
                    }}
                    className={`flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-[13px] transition-colors ${
                      isActive
                        ? 'bg-[#141413] font-semibold text-[#FAF8F4]'
                        : 'text-[#3A3833] hover:bg-[#EFECE4]'
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>{label}</span>
                  </button>
                );
              })}
            </div>
          </section>
        )}

        {/* Tracked Competitors Watchlist (Mockup 1, 2 & 3 TAKİP EDİLEN RAKİPLER) */}
        <section
          aria-label="Takip edilen rakipler"
          className="border-t border-[#E4DFD4] pt-5"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="section-rule-heading editorial-kicker text-[#5C5851]">
              Takip Edilen Rakipler
            </h2>
            <span className="font-mono-tabular text-[11px] font-semibold text-[#78736A]">
              ({scopedCompanies.length})
            </span>
          </div>

          <div className="mt-2.5 divide-y divide-[#ECE7DD]">
            {(activeSector === 'all' || activeSector === 'fintech') && (
              <button
                type="button"
                aria-pressed={isRegulatoryActive}
                onClick={() => {
                  onSelectRegulatoryRadar();
                  if (isMobile) onCloseMobile();
                }}
                className={`flex w-full items-center justify-between gap-2 py-2 text-left transition-colors ${
                  isRegulatoryActive
                    ? 'bg-[#FEF2F2] px-2 -mx-2 rounded-sm text-[#991B1B]'
                    : 'text-[#3A3833] hover:text-[#141413]'
                }`}
              >
                <span className="flex min-w-0 items-center gap-2">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-[3px] bg-[#991B1B] text-white">
                    <Scale className="h-3 w-3" aria-hidden="true" />
                  </span>
                  <span className="truncate text-[12.5px] font-semibold">
                    BDDK / TCMB Radarı
                  </span>
                </span>
                <span className="shrink-0 rounded-[2px] border border-[#F8C7C7] bg-[#FEF2F2] px-1.5 py-0.5 text-[9.5px] font-bold tracking-wider text-[#991B1B] uppercase">
                  Mevzuat
                </span>
              </button>
            )}

            {displayedCompanies.map((company) => {
              const isSelected =
                activeTab === 'feed' && selectedCompany === company.slug;
              const badge = getCompanyBrandBadge(company.slug, company.name);
              return (
                <div
                  key={company.id}
                  className={`group flex items-center justify-between gap-1.5 py-2 transition-colors ${
                    isSelected
                      ? 'bg-[#EFECE4] px-2 -mx-2 rounded-sm'
                      : 'hover:bg-[#EFECE4]/50 hover:px-1.5 hover:-mx-1.5 hover:rounded-sm'
                  }`}
                >
                  <button
                    type="button"
                    aria-pressed={isSelected}
                    onClick={() => {
                      onSelectCompany(isSelected ? undefined : company.slug);
                      if (isMobile) onCloseMobile();
                    }}
                    className="flex min-w-0 flex-1 items-center gap-2 text-left"
                  >
                    <span
                      className="flex h-5 w-5 shrink-0 items-center justify-center rounded-[3px] font-display text-[9px] font-extrabold tracking-tight"
                      style={{
                        backgroundColor: badge.bg,
                        color: badge.text,
                      }}
                      aria-hidden="true"
                    >
                      {badge.monogram}
                    </span>

                    <div className="min-w-0 flex-1">
                      <div className="flex items-baseline gap-1">
                        <span
                          className={`truncate text-[12.5px] leading-tight ${
                            isSelected
                              ? 'font-bold text-[#B91C1C]'
                              : company.enabled
                                ? 'font-semibold text-[#141413]'
                                : 'font-medium text-[#6E6A63]'
                          }`}
                        >
                          {company.name}
                        </span>
                        <span className="shrink-0 font-mono-tabular text-[9.5px] text-[#8A847A]">
                          {company.region === 'tr' ? 'TR' : 'GL'}
                        </span>
                      </div>

                      <div className="mt-0.5 flex items-center gap-1.5 text-[10.5px] text-[#78736A]">
                        <span className="font-mono-tabular">
                          {company.insight_count > 0
                            ? `${company.insight_count} sinyal`
                            : company.enabled
                              ? 'aktif takip'
                              : 'izlemede'}
                        </span>
                        {company.latest_rating !== null && (
                          <>
                            <span aria-hidden="true">·</span>
                            <span className="inline-flex items-center gap-0.5 font-mono-tabular text-[#5C5851]">
                              <Star
                                className="h-2.5 w-2.5 fill-[#C27803] text-[#C27803]"
                                aria-hidden="true"
                              />
                              {company.latest_rating.toFixed(1)}
                            </span>
                          </>
                        )}
                      </div>
                    </div>
                  </button>

                  <div className="flex shrink-0 items-center gap-1">
                    {company.insight_count > 0 && (
                      <MiniActivitySparkline
                        slug={company.slug}
                        count={company.insight_count}
                        rating={company.latest_rating}
                      />
                    )}
                    <button
                      type="button"
                      aria-label={`${company.name} şirket profilini aç`}
                      title={`${company.name} mağaza metrikleri & sürüm geçmişi`}
                      onMouseEnter={() => prefetchCompanySnapshots(company.slug)}
                      onFocus={() => prefetchCompanySnapshots(company.slug)}
                      onClick={() => {
                        onOpenCompanyDrawer(company.slug);
                        if (isMobile) onCloseMobile();
                      }}
                      className="rounded-sm p-1 text-[#78736A] transition-colors hover:bg-white hover:text-[#141413]"
                    >
                      <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          {scopedCompanies.length > visibleLimit && (
            <button
              type="button"
              onClick={() => setShowAllCompanies((prev) => !prev)}
              className="mt-2.5 inline-flex w-full items-center justify-center gap-1 rounded-sm border border-[#DDD7CA] bg-white px-2.5 py-1.5 text-[11px] font-semibold text-[#3A3833] transition-colors hover:border-[#141413] hover:text-[#141413]"
            >
              {showAllCompanies ? (
                <>
                  <span>Daha az göster</span>
                  <ChevronUp className="h-3 w-3" aria-hidden="true" />
                </>
              ) : (
                <>
                  <span>+{hiddenCount} rakip daha göster</span>
                  <ChevronDown className="h-3 w-3" aria-hidden="true" />
                </>
              )}
            </button>
          )}
        </section>

        {/* Compact Editorial Market Pulse Box (30-Day Telemetry) */}
        <section
          aria-label="Piyasa nabzı özeti"
          className="border-t border-[#E4DFD4] pt-5"
        >
          <h2 className="section-rule-heading editorial-kicker text-[#5C5851]">
            Piyasa Nabzı · 30 Gün
          </h2>
          <dl className="mt-3 grid grid-cols-2 gap-px overflow-hidden rounded-sm border border-[#DFD9CC] bg-[#DFD9CC]">
            <div className="bg-[#FAF8F4] p-2.5">
              <dt className="text-[10px] font-semibold tracking-wider text-[#78736A] uppercase">
                Sinyal
              </dt>
              <dd className="mt-1 font-display text-lg leading-none font-extrabold text-[#141413] tabular-nums">
                {stats ? stats.total_insights : '—'}
              </dd>
            </div>
            <div className="bg-[#FAF8F4] p-2.5">
              <dt className="text-[10px] font-semibold tracking-wider text-[#78736A] uppercase">
                Kritik (4–5)
              </dt>
              <dd className="mt-1 font-display text-lg leading-none font-extrabold text-[#B91C1C] tabular-nums">
                {stats ? stats.high_impact_count : '—'}
              </dd>
            </div>
            <div className="bg-[#FAF8F4] p-2.5">
              <dt className="text-[10px] font-semibold tracking-wider text-[#78736A] uppercase">
                Anomali
              </dt>
              <dd className="mt-1 font-display text-lg leading-none font-extrabold text-[#92400E] tabular-nums">
                {stats ? stats.anomaly_count : '—'}
              </dd>
            </div>
            <div className="bg-[#FAF8F4] p-2.5">
              <dt className="text-[10px] font-semibold tracking-wider text-[#78736A] uppercase">
                Aktif Rakip
              </dt>
              <dd className="mt-1 font-mono-tabular text-sm leading-tight font-bold text-[#141413]">
                {enabledCount}/{trackedCount}
              </dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sticky Left Editorial Rail */}
      {!desktopHidden && (
        <aside
          aria-label="Sektör ve rakip listesi"
          className="hidden lg:block lg:w-[244px] lg:shrink-0 lg:border-r lg:border-[#E4DFD4] lg:pr-6"
        >
          <div className="lg:sticky lg:top-[116px] lg:max-h-[calc(100vh-132px)] lg:overflow-y-auto lg:pr-1 no-scrollbar">
            {renderRailContent(false)}
          </div>
        </aside>
      )}

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#141413]/55 backdrop-blur-[2px]"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside
            aria-label="Mobil rakip ve bölüm menüsü"
            className="relative z-10 flex h-full w-[296px] max-w-[86vw] flex-col border-r border-[#CFC8BA] bg-[#F7F5F0] shadow-2xl"
          >
            {renderRailContent(true)}
          </aside>
        </div>
      )}
    </>
  );
}

/** Crisp 28x14 editorial sparkline reflecting signal volume & store health */
function MiniActivitySparkline({
  slug,
  count,
  rating,
}: {
  slug: string;
  count: number;
  rating: number | null;
}) {
  const seed = hashString(slug);
  const strokeColor =
    count >= 4 ? '#B91C1C' : rating !== null && rating >= 4.4 ? '#047857' : '#5C5851';

  const pts = [0, 1, 2, 3, 4, 5].map((i) => {
    const x = i * 5.2 + 1;
    const baseWave = ((seed >> (i * 3)) & 7) / 7;
    const trendLift = i === 5 ? Math.min(1, count / 6) : baseWave * 0.75;
    const y = 13 - Math.round(trendLift * 10);
    return `${x.toFixed(1)},${y}`;
  });

  return (
    <svg
      width="28"
      height="14"
      viewBox="0 0 28 14"
      fill="none"
      aria-hidden="true"
      className="shrink-0 opacity-85"
    >
      <polyline
        points={pts.join(' ')}
        stroke={strokeColor}
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
