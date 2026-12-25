import { memo, useEffect, useMemo, useRef, useState } from 'react';
import { Flame, Menu, Radio, Search, X } from 'lucide-react';
import { prefetchDigests, prefetchSector } from '../lib/api';
import {
  formatMastheadDate,
  type SectorFilter,
} from '../lib/labels';
import type {
  CompanyOut,
  DataSource,
  SignalType,
  StatsSummaryResponse,
} from '../types/api';
import { KestrelLogo } from './KestrelLogo';
import type { ActiveTab } from './Sidebar';

interface HeaderProps {
  activeSector: SectorFilter;
  onSelectSector: (sector: SectorFilter) => void;
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  selectedCompany?: string;
  selectedSignalType?: SignalType;
  onSelectCompany: (slug?: string) => void;
  onSelectRegulatoryRadar: () => void;
  companies: CompanyOut[];
  stats: StatsSummaryResponse | null;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  criticalOnly: boolean;
  onToggleCritical: () => void;
  dataSource: DataSource | null;
  onOpenMobileMenu: () => void;
}

const SECTOR_NAV_ITEMS: Array<{ id: SectorFilter; label: string }> = [
  { id: 'all', label: 'Ana Akış' },
  { id: 'fintech', label: 'Fintech' },
  { id: 'gaming', label: 'Mobil Oyun' },
  { id: 'mobile_apps', label: 'Mobil Uygulama' },
];

export const Header = memo(function Header({
  activeSector,
  onSelectSector,
  activeTab,
  onSelectTab,
  selectedCompany,
  selectedSignalType,
  onSelectCompany,
  onSelectRegulatoryRadar,
  companies,
  stats,
  searchQuery,
  onSearchChange,
  criticalOnly,
  onToggleCritical,
  dataSource,
  onOpenMobileMenu,
}: HeaderProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const mobileInputRef = useRef<HTMLInputElement>(null);
  const [localQuery, setLocalQuery] = useState(searchQuery);
  const [mobileSearchOpen, setMobileSearchOpen] = useState(false);

  const todayLabel = useMemo(() => formatMastheadDate(), []);

  useEffect(() => {
    setLocalQuery(searchQuery);
  }, [searchQuery]);

  // Global ⌘K / Ctrl+K shortcut to focus search
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        inputRef.current?.focus();
        inputRef.current?.select();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // Debounce search input updates
  useEffect(() => {
    const trimmed = localQuery.trim();
    if (trimmed === searchQuery) return;
    const timer = window.setTimeout(() => {
      onSearchChange(trimmed);
    }, 240);
    return () => window.clearTimeout(timer);
  }, [localQuery, searchQuery, onSearchChange]);

  const tickerCompanies = useMemo(() => {
    const scoped =
      activeSector === 'all'
        ? companies
        : companies.filter((c) => c.sector === activeSector);
    const active = scoped
      .filter((c) => c.insight_count > 0 || c.enabled)
      .sort((a, b) => {
        if (b.insight_count !== a.insight_count) {
          return b.insight_count - a.insight_count;
        }
        if (a.enabled !== b.enabled) return a.enabled ? -1 : 1;
        return a.name.localeCompare(b.name, 'tr');
      });
    return active.slice(0, 12);
  }, [companies, activeSector]);

  const isRegulatoryTabActive =
    activeTab === 'feed' &&
    selectedSignalType === 'regulatory' &&
    !selectedCompany;

  return (
    <>
      {/* Row 1: Live Signal Ticker Strip (scrolls naturally so sticky bar stays slim) */}
      <div className="border-b border-[#E4DFD4] bg-[#EFECE4] text-[#141413]">
        <div className="mx-auto flex h-9 max-w-[1440px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <span className="inline-flex shrink-0 items-center gap-1.5 bg-[#B91C1C] px-2 py-0.5 font-sans text-[10px] font-bold tracking-[0.1em] text-[#FAF8F4] uppercase">
              <Radio className="h-3 w-3" aria-hidden="true" />
              <span>Canlı Sinyaller</span>
            </span>

            <div
              className="no-scrollbar flex min-w-0 flex-1 items-center gap-3 overflow-x-auto whitespace-nowrap"
              aria-label="Aktif rakip sinyal bandı"
            >
              {tickerCompanies.map((company) => {
                const isSelected =
                  activeTab === 'feed' && selectedCompany === company.slug;
                return (
                  <button
                    key={company.id}
                    type="button"
                    onClick={() =>
                      onSelectCompany(isSelected ? undefined : company.slug)
                    }
                    className={`inline-flex shrink-0 items-center gap-1.5 text-[11.5px] transition-colors ${
                      isSelected
                        ? 'font-bold text-[#B91C1C] underline decoration-[#B91C1C] underline-offset-4'
                        : 'text-[#3A3833] hover:text-[#141413]'
                    }`}
                  >
                    <span className="font-bold tracking-tight uppercase">
                      {company.name}
                    </span>
                    <span className="font-mono-tabular text-[11px] text-[#6E6A63]">
                      {company.insight_count > 0
                        ? `${company.insight_count} sinyal`
                        : 'izlemede'}
                    </span>
                    {company.insight_count >= 3 && (
                      <span
                        className="text-[9px] text-[#B91C1C]"
                        aria-hidden="true"
                      >
                        ▲
                      </span>
                    )}
                  </button>
                );
              })}

              {(activeSector === 'all' || activeSector === 'fintech') && (
                <button
                  type="button"
                  onClick={onSelectRegulatoryRadar}
                  className={`inline-flex shrink-0 items-center gap-1.5 text-[11.5px] transition-colors ${
                    isRegulatoryTabActive
                      ? 'font-bold text-[#B91C1C]'
                      : 'text-[#3A3833] hover:text-[#141413]'
                  }`}
                >
                  <span className="font-bold uppercase">BDDK / TCMB</span>
                  <span className="text-[11px] text-[#6E6A63]">
                    Mevzuat Radarı
                  </span>
                </button>
              )}
            </div>
          </div>

          {/* Right Live Telemetry Summary */}
          <div className="hidden shrink-0 items-center gap-3 border-l border-[#D8D2C5] pl-3 text-[11px] md:flex">
            {stats && (
              <span className="font-mono-tabular text-[#5C5851]">
                <strong className="font-semibold text-[#141413]">
                  {stats.total_insights}
                </strong>{' '}
                Sinyal ·{' '}
                <strong className="font-semibold text-[#B91C1C]">
                  {stats.high_impact_count}
                </strong>{' '}
                Kritik
              </span>
            )}
            <SourceStatusIndicator dataSource={dataSource} />
          </div>
        </div>
      </div>

      {/* Sticky Compact Masthead + Section Navigation */}
      <header className="sticky top-0 z-30 bg-[#FAF8F4]/98 backdrop-blur-sm">
        {/* Row 2: Editorial Masthead */}
        <div className="border-b border-[#E4DFD4] bg-[#FAF8F4]">
          <div className="mx-auto flex h-14 max-w-[1440px] items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          {/* Left: Mobile Drawer Toggle + Kestrel Masthead Wordmark */}
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={onOpenMobileMenu}
              aria-label="Rakipler ve sektör menüsünü aç"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-[#D8D2C5] bg-white text-[#3A3833] transition-colors hover:border-[#141413] hover:text-[#141413] lg:hidden"
            >
              <Menu className="h-4 w-4" aria-hidden="true" />
            </button>

            <button
              type="button"
              onClick={() => {
                onSelectTab('feed');
                onSelectSector('all');
                onSelectCompany(undefined);
              }}
              className="group flex items-center gap-3 text-left"
              aria-label="Kestrel Ana Akışa dön"
            >
              <KestrelLogo className="h-9 w-9 shrink-0 transition-transform group-hover:scale-[1.03]" />
              <div className="flex items-baseline gap-1">
                <span className="font-display text-[21px] leading-none font-extrabold tracking-[-0.03em] text-[#141413] sm:text-[24px]">
                  Kestrel
                </span>
                <span className="hidden font-editorial text-[20px] leading-none font-semibold text-[#3A3833] sm:inline">
                  İstihbarat
                </span>
                <span
                  className="font-display text-[24px] leading-none font-extrabold text-[#B91C1C]"
                  aria-hidden="true"
                >
                  .
                </span>
              </div>
            </button>

            <div className="hidden h-7 w-px bg-[#DFD9CC] xl:block" aria-hidden="true" />

            <div className="hidden xl:block">
              <p className="text-[10px] leading-tight font-bold tracking-[0.11em] text-[#5C5851] uppercase">
                Fintech, Oyun &amp; Mobil Uygulama
              </p>
              <p className="text-[10px] leading-tight font-medium tracking-[0.06em] text-[#78736A] uppercase">
                Rekabet İstihbaratı · {todayLabel}
              </p>
            </div>
          </div>

          {/* Right: Search + Critical Filter CTA */}
          <div className="flex shrink-0 items-center gap-2.5">
            <div className="hidden w-60 md:block lg:w-72">
              <div className="relative">
                <Search
                  className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-[#78736A]"
                  aria-hidden="true"
                />
                <input
                  ref={inputRef}
                  type="search"
                  value={localQuery}
                  onChange={(e) => setLocalQuery(e.target.value)}
                  placeholder="Haber, rakip veya PM çıkarımı ara..."
                  aria-label="Haber, rakip veya PM çıkarımı ara"
                  className="h-9 w-full rounded-md border border-[#D8D2C5] bg-white pr-12 pl-9 text-xs text-[#141413] placeholder:text-[#8A847A] transition-colors focus:border-[#141413] focus:outline-none"
                />
                {localQuery ? (
                  <button
                    type="button"
                    onClick={() => {
                      setLocalQuery('');
                      onSearchChange('');
                    }}
                    aria-label="Aramayı temizle"
                    className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-0.5 text-[#78736A] hover:text-[#141413]"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                ) : (
                  <kbd className="pointer-events-none absolute top-1/2 right-2.5 -translate-y-1/2 rounded border border-[#E4DFD4] bg-[#F7F5F0] px-1.5 py-0.5 font-mono-tabular text-[10px] font-medium text-[#78736A]">
                    ⌘K
                  </kbd>
                )}
              </div>
            </div>

            <button
              type="button"
              aria-expanded={mobileSearchOpen}
              aria-label="Arama çubuğunu aç"
              onClick={() => {
                setMobileSearchOpen((prev) => {
                  const next = !prev;
                  if (next) {
                    window.setTimeout(() => mobileInputRef.current?.focus(), 0);
                  }
                  return next;
                });
              }}
              className={`inline-flex h-9 w-9 items-center justify-center rounded-md border transition-colors md:hidden ${
                mobileSearchOpen || localQuery
                  ? 'border-[#141413] bg-[#141413] text-white'
                  : 'border-[#D8D2C5] bg-white text-[#3A3833] hover:border-[#141413]'
              }`}
            >
              <Search className="h-4 w-4" aria-hidden="true" />
            </button>

            {activeTab === 'feed' && (
              <button
                type="button"
                aria-pressed={criticalOnly}
                onClick={onToggleCritical}
                className={`inline-flex h-9 items-center gap-1.5 rounded-md border px-3 text-xs font-bold tracking-[0.02em] whitespace-nowrap transition-colors ${
                  criticalOnly
                    ? 'border-[#991B1B] bg-[#B91C1C] text-white'
                    : 'border-[#D8D2C5] bg-white text-[#141413] hover:border-[#B91C1C] hover:text-[#B91C1C]'
                }`}
              >
                <Flame
                  className={`h-3.5 w-3.5 ${
                    criticalOnly ? 'text-white' : 'text-[#B91C1C]'
                  }`}
                  aria-hidden="true"
                />
                <span className="hidden sm:inline">Kritik Alarmlar (4–5)</span>
                <span className="sm:hidden">Kritik</span>
              </button>
            )}
          </div>
        </div>

        {/* Expandable Mobile Search Bar */}
        {mobileSearchOpen && (
          <div className="border-t border-[#E4DFD4] bg-[#F7F5F0] px-4 py-2.5 md:hidden">
            <div className="relative">
              <Search
                className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-[#78736A]"
                aria-hidden="true"
              />
              <input
                ref={mobileInputRef}
                type="search"
                value={localQuery}
                onChange={(e) => setLocalQuery(e.target.value)}
                placeholder="Haber, rakip veya PM çıkarımı ara..."
                aria-label="Haber, rakip veya PM çıkarımı ara"
                className="h-9 w-full rounded-md border border-[#D8D2C5] bg-white pr-9 pl-9 text-xs text-[#141413] placeholder:text-[#8A847A] focus:border-[#141413] focus:outline-none"
              />
              {localQuery && (
                <button
                  type="button"
                  onClick={() => {
                    setLocalQuery('');
                    onSearchChange('');
                  }}
                  aria-label="Aramayı temizle"
                  className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-0.5 text-[#78736A] hover:text-[#141413]"
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Row 3: Primary Editorial Section Navigation */}
      <nav
        aria-label="Ana yayın bölümleri"
        className="border-b border-[#CFC8BA] bg-[#FAF8F4]"
      >
        <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <ul className="no-scrollbar flex items-center gap-1 overflow-x-auto sm:gap-2">
            {SECTOR_NAV_ITEMS.map((item) => {
              const isCurrent =
                activeTab === 'feed' &&
                activeSector === item.id &&
                !isRegulatoryTabActive;
              return (
                <li key={item.id} className="shrink-0">
                  <button
                    type="button"
                    aria-current={isCurrent ? 'page' : undefined}
                    onMouseEnter={() =>
                      prefetchSector(item.id === 'all' ? undefined : item.id)
                    }
                    onFocus={() =>
                      prefetchSector(item.id === 'all' ? undefined : item.id)
                    }
                    onClick={() => {
                      onSelectTab('feed');
                      onSelectSector(item.id);
                    }}
                    className={`relative block px-2.5 py-2.5 text-[11.5px] font-bold tracking-[0.08em] uppercase whitespace-nowrap transition-colors sm:px-3 ${
                      isCurrent
                        ? 'text-[#141413]'
                        : 'text-[#5C5851] hover:text-[#141413]'
                    }`}
                  >
                    {item.label}
                    {isCurrent && (
                      <span
                        className="absolute inset-x-2 bottom-0 h-[2.5px] bg-[#B91C1C]"
                        aria-hidden="true"
                      />
                    )}
                  </button>
                </li>
              );
            })}

            <li className="shrink-0">
              <button
                type="button"
                aria-current={isRegulatoryTabActive ? 'page' : undefined}
                onClick={onSelectRegulatoryRadar}
                className={`relative block px-2.5 py-2.5 text-[11.5px] font-bold tracking-[0.08em] uppercase whitespace-nowrap transition-colors sm:px-3 ${
                  isRegulatoryTabActive
                    ? 'text-[#141413]'
                    : 'text-[#5C5851] hover:text-[#141413]'
                }`}
              >
                Regülasyon
                {isRegulatoryTabActive && (
                  <span
                    className="absolute inset-x-2 bottom-0 h-[2.5px] bg-[#B91C1C]"
                    aria-hidden="true"
                  />
                )}
              </button>
            </li>

            <li
              aria-hidden="true"
              className="mx-1 hidden h-4 w-px shrink-0 bg-[#D8D2C5] sm:block"
            />

            <li className="shrink-0">
              <button
                type="button"
                aria-current={activeTab === 'digests' ? 'page' : undefined}
                onMouseEnter={() => prefetchDigests(activeSector)}
                onFocus={() => prefetchDigests(activeSector)}
                onClick={() => onSelectTab('digests')}
                className={`relative block px-2.5 py-2.5 text-[11.5px] font-bold tracking-[0.08em] uppercase whitespace-nowrap transition-colors sm:px-3 ${
                  activeTab === 'digests'
                    ? 'text-[#141413]'
                    : 'text-[#5C5851] hover:text-[#141413]'
                }`}
              >
                Haftalık Özetler
                {activeTab === 'digests' && (
                  <span
                    className="absolute inset-x-2 bottom-0 h-[2.5px] bg-[#B91C1C]"
                    aria-hidden="true"
                  />
                )}
              </button>
            </li>

            <li className="shrink-0">
              <button
                type="button"
                aria-current={activeTab === 'pipeline' ? 'page' : undefined}
                onClick={() => onSelectTab('pipeline')}
                className={`relative block px-2.5 py-2.5 text-[11.5px] font-bold tracking-[0.08em] uppercase whitespace-nowrap transition-colors sm:px-3 ${
                  activeTab === 'pipeline'
                    ? 'text-[#141413]'
                    : 'text-[#5C5851] hover:text-[#141413]'
                }`}
              >
                Pipeline Sağlığı
                {activeTab === 'pipeline' && (
                  <span
                    className="absolute inset-x-2 bottom-0 h-[2.5px] bg-[#B91C1C]"
                    aria-hidden="true"
                  />
                )}
              </button>
            </li>
          </ul>

          <div className="hidden shrink-0 items-center gap-2 text-[11px] font-medium text-[#78736A] md:flex lg:hidden">
            <SourceStatusIndicator dataSource={dataSource} />
          </div>
        </div>
      </nav>
    </header>
    </>
  );
});

function SourceStatusIndicator({
  dataSource,
}: {
  dataSource: DataSource | null;
}) {
  if (dataSource === 'supabase') {
    return (
      <span
        className="inline-flex items-center gap-1.5 font-semibold text-[#065F46]"
        title="Veriler canlı Supabase veritabanından geliyor"
      >
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#059669]"
          aria-hidden="true"
        />
        Supabase Aktif
      </span>
    );
  }

  if (dataSource === 'local') {
    return (
      <span
        className="inline-flex items-center gap-1.5 font-semibold text-[#065F46]"
        title="Veriler lokal analiz veritabanından geliyor"
      >
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#059669]"
          aria-hidden="true"
        />
        Lokal Veri
      </span>
    );
  }

  if (dataSource === 'mock') {
    return (
      <span
        className="inline-flex items-center gap-1.5 font-semibold text-[#92400E]"
        title="Örnek önizleme seti görüntüleniyor"
      >
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#D97706]"
          aria-hidden="true"
        />
        Önizleme
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 text-[#78736A]">
      <span
        className="h-1.5 w-1.5 rounded-full bg-[#A8A29E]"
        aria-hidden="true"
      />
      Bağlanıyor
    </span>
  );
}
