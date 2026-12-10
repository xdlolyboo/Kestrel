import { useEffect, useMemo } from 'react';
import {
  Activity,
  ArrowUpRight,
  FileText,
  Gamepad2,
  Landmark,
  Radar,
  Scale,
  Smartphone,
  X,
} from 'lucide-react';
import {
  prefetchCompanySnapshots,
  prefetchDigests,
  prefetchSector,
} from '../lib/api';
import type {
  CompanyOut,
  DataSource,
  Sector,
  SignalType,
  StatsSummaryResponse,
} from '../types/api';

export type ActiveTab = 'feed' | 'digests' | 'pipeline';

interface SidebarProps {
  activeSector: Sector;
  onSelectSector: (sector: Sector) => void;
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
}

const NAV_ITEMS: Array<{ id: ActiveTab; label: string; icon: typeof Radar }> = [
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
  dataSource,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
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

  const sectorCompanies = useMemo(
    () =>
      companies
        .filter((company) => company.sector === activeSector)
        .sort((a, b) => {
          if (a.enabled !== b.enabled) return a.enabled ? -1 : 1;
          if (b.insight_count !== a.insight_count) {
            return b.insight_count - a.insight_count;
          }
          return a.name.localeCompare(b.name, 'tr');
        }),
    [companies, activeSector],
  );

  const trackedCount =
    stats?.tracked_companies ?? sectorCompanies.length;
  const enabledCount =
    stats?.enabled_companies ??
    sectorCompanies.filter((company) => company.enabled).length;
  const coveragePct =
    trackedCount > 0 ? Math.min(100, Math.round((enabledCount / trackedCount) * 100)) : 0;

  const isFintech = activeSector === 'fintech';
  const isGaming = activeSector === 'gaming';
  const isMobileApps = activeSector === 'mobile_apps';
  const sectorTextAccent = isFintech
    ? 'text-[#4ADE80]'
    : isGaming
      ? 'text-[#A78BFA]'
      : 'text-[#38BDF8]';
  const sectorDotAccent = isFintech
    ? 'bg-[#22C55E] shadow-[0_0_8px_#22C55E]'
    : isGaming
      ? 'bg-[#A78BFA] shadow-[0_0_8px_#A78BFA]'
      : 'bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]';
  const isRegulatoryActive =
    activeTab === 'feed' &&
    isFintech &&
    selectedSignalType === 'regulatory' &&
    !selectedCompany;

  const renderRailContent = (isMobile: boolean) => (
    <div className="flex h-full flex-col bg-[#0C0C0E] text-[#FAFAFA]">
      {/* Brand Header */}
      <div className="flex h-14 shrink-0 items-center justify-between border-b border-[#202024] px-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#2A2A30] bg-[#141417]">
            <Radar
              className={`h-4 w-4 ${sectorTextAccent}`}
              aria-hidden="true"
            />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-[14px] font-bold tracking-tight text-[#FAFAFA]">
              Kestrel
            </span>
            <span className="inline-flex items-center gap-1 rounded border border-[#242428] bg-[#141416] px-1.5 py-0.5 font-mono text-[10px] text-[#71717A]">
              <span
                className={`h-1.5 w-1.5 rounded-full ${sectorDotAccent}`}
                aria-hidden="true"
              />
              Beta
            </span>
          </div>
        </div>

        {isMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Kenar menüyü kapat"
            className="rounded-lg border border-[#242428] bg-[#161618] p-1.5 text-[#71717A] transition-colors hover:border-[#32323A] hover:text-[#FAFAFA]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        )}
      </div>

      {/* Scrollable Body */}
      <div className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {/* Sector Exclusive Switcher */}
        <section aria-label="Sektör seçimi">
          <p className="px-2 text-[10px] font-semibold tracking-[0.12em] text-[#71717A] uppercase">
            Sektör
          </p>
          <div className="mt-2 space-y-1.5">
            <button
              type="button"
              aria-pressed={isFintech}
              onMouseEnter={() => prefetchSector('fintech')}
              onFocus={() => prefetchSector('fintech')}
              onClick={() => {
                onSelectSector('fintech');
                if (isMobile) onCloseMobile();
              }}
              className={`group flex w-full items-center justify-between rounded-lg border px-3 py-2.5 text-left transition-all ${
                isFintech
                  ? 'border-[#22C55E]/35 bg-[#151A17] text-[#FAFAFA] shadow-[0_0_18px_-6px_rgba(34,197,94,0.45)]'
                  : 'border-[#202024] bg-[#121215] text-[#B4B4BC] hover:border-[#2C2C32] hover:bg-[#161619] hover:text-[#FAFAFA]'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <span
                  className={`flex h-7 w-7 items-center justify-center rounded-md border ${
                    isFintech
                      ? 'border-[#22C55E]/35 bg-[#22C55E]/15 text-[#4ADE80]'
                      : 'border-[#242428] bg-[#18181B] text-[#71717A] group-hover:text-[#B4B4BC]'
                  }`}
                >
                  <Landmark className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                <span>
                  <span className="block text-[13px] font-semibold leading-tight">
                    Fintech
                  </span>
                  <span className="block text-[10px] text-[#71717A]">
                    TR &amp; Global ödeme, yatırım, BDDK
                  </span>
                </span>
              </span>
              <span
                className={`h-2 w-2 rounded-full transition-all ${
                  isFintech
                    ? 'bg-[#22C55E] shadow-[0_0_8px_#22C55E]'
                    : 'bg-[#2A2A30]'
                }`}
                aria-hidden="true"
              />
            </button>

            <button
              type="button"
              aria-pressed={isGaming}
              onMouseEnter={() => prefetchSector('gaming')}
              onFocus={() => prefetchSector('gaming')}
              onClick={() => {
                onSelectSector('gaming');
                if (isMobile) onCloseMobile();
              }}
              className={`group flex w-full items-center justify-between rounded-lg border px-3 py-2.5 text-left transition-all ${
                isGaming
                  ? 'border-[#818CF8]/35 bg-[#16151D] text-[#FAFAFA] shadow-[0_0_18px_-6px_rgba(129,140,248,0.45)]'
                  : 'border-[#202024] bg-[#121215] text-[#B4B4BC] hover:border-[#2C2C32] hover:bg-[#161619] hover:text-[#FAFAFA]'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <span
                  className={`flex h-7 w-7 items-center justify-center rounded-md border ${
                    isGaming
                      ? 'border-[#818CF8]/35 bg-[#818CF8]/15 text-[#A78BFA]'
                      : 'border-[#242428] bg-[#18181B] text-[#71717A] group-hover:text-[#B4B4BC]'
                  }`}
                >
                  <Gamepad2 className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                <span>
                  <span className="block text-[13px] font-semibold leading-tight">
                    Mobil Oyun
                  </span>
                  <span className="block text-[10px] text-[#71717A]">
                    ABD, Avrupa, Asya &amp; TR LiveOps
                  </span>
                </span>
              </span>
              <span
                className={`h-2 w-2 rounded-full transition-all ${
                  isGaming
                    ? 'bg-[#A78BFA] shadow-[0_0_8px_#A78BFA]'
                    : 'bg-[#2A2A30]'
                }`}
                aria-hidden="true"
              />
            </button>

            <button
              type="button"
              aria-pressed={isMobileApps}
              onMouseEnter={() => prefetchSector('mobile_apps')}
              onFocus={() => prefetchSector('mobile_apps')}
              onClick={() => {
                onSelectSector('mobile_apps');
                if (isMobile) onCloseMobile();
              }}
              className={`group flex w-full items-center justify-between rounded-lg border px-3 py-2.5 text-left transition-all ${
                isMobileApps
                  ? 'border-[#38BDF8]/35 bg-[#12191E] text-[#FAFAFA] shadow-[0_0_18px_-6px_rgba(56,189,248,0.45)]'
                  : 'border-[#202024] bg-[#121215] text-[#B4B4BC] hover:border-[#2C2C32] hover:bg-[#161619] hover:text-[#FAFAFA]'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <span
                  className={`flex h-7 w-7 items-center justify-center rounded-md border ${
                    isMobileApps
                      ? 'border-[#38BDF8]/35 bg-[#38BDF8]/15 text-[#38BDF8]'
                      : 'border-[#242428] bg-[#18181B] text-[#71717A] group-hover:text-[#B4B4BC]'
                  }`}
                >
                  <Smartphone className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                <span>
                  <span className="block text-[13px] font-semibold leading-tight">
                    Mobil Uygulama
                  </span>
                  <span className="block text-[10px] text-[#71717A]">
                    TR &amp; Global AI, abonelik, paywall
                  </span>
                </span>
              </span>
              <span
                className={`h-2 w-2 rounded-full transition-all ${
                  isMobileApps
                    ? 'bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]'
                    : 'bg-[#2A2A30]'
                }`}
                aria-hidden="true"
              />
            </button>
          </div>
        </section>

        {/* Views Navigation */}
        <nav aria-label="Görünümler">
          <p className="px-2 text-[10px] font-semibold tracking-[0.12em] text-[#71717A] uppercase">
            Görünümler
          </p>
          <div className="mt-2 space-y-1">
            {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
              const isActive = activeTab === id;
              return (
                <button
                  key={id}
                  type="button"
                  aria-current={isActive ? 'page' : undefined}
                  onMouseEnter={
                    id === 'digests'
                      ? () => prefetchDigests(activeSector)
                      : undefined
                  }
                  onFocus={
                    id === 'digests'
                      ? () => prefetchDigests(activeSector)
                      : undefined
                  }
                  onClick={() => {
                    onSelectTab(id);
                    if (isMobile) onCloseMobile();
                  }}
                  className={`flex w-full items-center gap-2.5 rounded-lg border px-3 py-2 text-[13px] font-medium transition-colors ${
                    isActive
                      ? 'border-[#2A2A30] bg-[#1B1B1F] text-[#FAFAFA]'
                      : 'border-transparent text-[#B4B4BC] hover:bg-[#141417] hover:text-[#FAFAFA]'
                  }`}
                >
                  <Icon
                    className={`h-4 w-4 shrink-0 ${
                      isActive ? sectorTextAccent : 'text-[#71717A]'
                    }`}
                    aria-hidden="true"
                  />
                  <span>{label}</span>
                </button>
              );
            })}
          </div>
        </nav>

        {/* Tracked Competitors */}
        <section aria-label="Takip edilen rakipler">
          <div className="flex items-center justify-between px-2">
            <p className="text-[10px] font-semibold tracking-[0.12em] text-[#71717A] uppercase">
              Takip Edilen Rakipler
            </p>
            <span className="font-mono text-[10px] text-[#71717A] tabular-nums">
              {sectorCompanies.length}
            </span>
          </div>

          <div className="mt-2 space-y-1">
            {isFintech && (
              <button
                type="button"
                aria-pressed={isRegulatoryActive}
                onClick={() => {
                  onSelectRegulatoryRadar();
                  if (isMobile) onCloseMobile();
                }}
                className={`flex w-full items-center justify-between rounded-lg border px-2.5 py-1.5 text-left text-[12.5px] transition-colors ${
                  isRegulatoryActive
                    ? 'border-[#F59E0B]/35 bg-[#F59E0B]/10 text-[#FAFAFA]'
                    : 'border-transparent text-[#B4B4BC] hover:border-[#242428] hover:bg-[#141417] hover:text-[#FAFAFA]'
                }`}
              >
                <span className="flex min-w-0 items-center gap-2">
                  <Scale
                    className="h-3.5 w-3.5 shrink-0 text-[#F59E0B]"
                    aria-hidden="true"
                  />
                  <span className="truncate font-medium">BDDK / TCMB Radarı</span>
                </span>
                <span className="rounded border border-[#F59E0B]/30 bg-[#F59E0B]/10 px-1.5 py-0.5 text-[10px] font-semibold text-[#FBBF24]">
                  Mevzuat
                </span>
              </button>
            )}

            {sectorCompanies.map((company) => {
              const isSelected =
                activeTab === 'feed' && selectedCompany === company.slug;
              const statusDotClass = company.enabled
                ? isFintech
                  ? 'bg-[#22C55E] shadow-[0_0_6px_rgba(34,197,94,0.65)]'
                  : isGaming
                    ? 'bg-[#A78BFA] shadow-[0_0_6px_rgba(167,139,250,0.65)]'
                    : 'bg-[#38BDF8] shadow-[0_0_6px_rgba(56,189,248,0.65)]'
                : 'bg-[#3F3F46]';

              return (
                <div
                  key={company.id}
                  className={`group flex items-center justify-between gap-1 rounded-lg border px-2 py-1.5 transition-colors ${
                    isSelected
                      ? 'border-[#32323A] bg-[#1B1B1F] text-[#FAFAFA]'
                      : 'border-transparent text-[#B4B4BC] hover:border-[#222227] hover:bg-[#141417] hover:text-[#FAFAFA]'
                  }`}
                >
                  <button
                    type="button"
                    aria-pressed={isSelected}
                    onClick={() => {
                      onSelectCompany(isSelected ? undefined : company.slug);
                      if (isMobile) onCloseMobile();
                    }}
                    className="flex min-w-0 flex-1 items-center gap-2 text-left text-[12.5px]"
                  >
                    <span
                      className={`h-1.5 w-1.5 shrink-0 rounded-full ${statusDotClass}`}
                      title={company.enabled ? 'Aktif takip' : 'Pasif'}
                      aria-hidden="true"
                    />
                    <span className="truncate font-medium">{company.name}</span>
                  </button>

                  <div className="flex shrink-0 items-center gap-1">
                    <span
                      className="rounded border border-[#242428] bg-[#141417] px-1 py-0.5 font-mono text-[9px] leading-none font-semibold text-[#71717A]"
                      title={company.region === 'tr' ? 'Türkiye' : 'Global'}
                    >
                      {company.region === 'tr' ? 'TR' : 'GL'}
                    </span>
                    <span className="rounded bg-[#18181C] px-1.5 py-0.5 font-mono text-[10px] text-[#71717A] tabular-nums">
                      {company.insight_count}
                    </span>
                    <button
                      type="button"
                      aria-label={`${company.name} detayını aç`}
                      title={`${company.name} detayını aç`}
                      onMouseEnter={() => prefetchCompanySnapshots(company.slug)}
                      onFocus={() => prefetchCompanySnapshots(company.slug)}
                      onClick={() => {
                        onOpenCompanyDrawer(company.slug);
                        if (isMobile) onCloseMobile();
                      }}
                      className="rounded border border-transparent p-1 text-[#71717A] transition-colors hover:border-[#32323A] hover:bg-[#1F1F24] hover:text-[#FAFAFA]"
                    >
                      <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      {/* Bottom Status Card */}
      <div className="shrink-0 border-t border-[#202024] p-3">
        <div className="dot-grid-card rounded-xl border border-[#242428] bg-[#141416] p-3">
          <div className="flex items-center justify-between gap-2">
            <SidebarDataSourceBadge dataSource={dataSource} />
            <span className="font-mono text-[11px] font-semibold text-[#FAFAFA] tabular-nums">
              {enabledCount}/{trackedCount}
            </span>
          </div>

          <div className="mt-2.5">
            <div className="flex items-center justify-between text-[10px] text-[#71717A]">
              <span>Aktif Rakip Kapsamı</span>
              <span className="tabular-nums">%{coveragePct}</span>
            </div>
            <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[#202024]">
              <div
                className={`h-full rounded-full transition-all duration-300 ${
                  isFintech
                    ? 'bg-[#22C55E]'
                    : isGaming
                      ? 'bg-[#818CF8]'
                      : 'bg-[#38BDF8]'
                }`}
                style={{ width: `${coveragePct}%` }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Fixed Rail */}
      <aside
        aria-label="Ana kenar çubuğu"
        className="hidden lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-[256px] lg:shrink-0 lg:flex-col lg:border-r lg:border-[#202024]"
      >
        {renderRailContent(false)}
      </aside>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/75 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside
            aria-label="Mobil navigasyon menüsü"
            className="relative z-10 flex h-full w-[272px] max-w-[85vw] flex-col border-r border-[#242428] bg-[#0C0C0E] shadow-2xl"
          >
            {renderRailContent(true)}
          </aside>
        </div>
      )}
    </>
  );
}

function SidebarDataSourceBadge({
  dataSource,
}: {
  dataSource: DataSource | null;
}) {
  if (dataSource === 'supabase') {
    return (
      <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[#4ADE80]">
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#22C55E] shadow-[0_0_8px_#22C55E]"
          aria-hidden="true"
        />
        Canlı Supabase
      </span>
    );
  }

  if (dataSource === 'local') {
    return (
      <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[#4ADE80]">
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#22C55E] shadow-[0_0_8px_#22C55E]"
          aria-hidden="true"
        />
        Canlı Lokal AI
      </span>
    );
  }

  if (dataSource === 'mock') {
    return (
      <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[#FBBF24]">
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#F59E0B] shadow-[0_0_8px_#F59E0B]"
          aria-hidden="true"
        />
        Önizleme Modu
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[#71717A]">
      <span className="h-1.5 w-1.5 rounded-full bg-[#52525B]" aria-hidden="true" />
      Bağlanıyor
    </span>
  );
}
