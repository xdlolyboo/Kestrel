import { memo, useEffect, useRef, useState } from 'react';
import { ChevronRight, Flame, Menu, Search, X } from 'lucide-react';
import { SECTOR_LABELS } from '../lib/labels';
import type { DataSource, Sector } from '../types/api';
import type { ActiveTab } from './Sidebar';

interface HeaderProps {
  activeSector: Sector;
  activeTab: ActiveTab;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  criticalOnly: boolean;
  onToggleCritical: () => void;
  dataSource: DataSource | null;
  onOpenMobileMenu: () => void;
}

const TAB_LABELS: Record<ActiveTab, string> = {
  feed: 'İstihbarat Akışı',
  digests: 'Haftalık Özetler',
  pipeline: 'Pipeline Sağlığı',
};

export const Header = memo(function Header({
  activeSector,
  activeTab,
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

  const sectorTextAccent =
    activeSector === 'fintech'
      ? 'text-[#4ADE80]'
      : activeSector === 'gaming'
        ? 'text-[#A78BFA]'
        : 'text-[#38BDF8]';
  const sectorDotBg =
    activeSector === 'fintech'
      ? 'bg-[#22C55E]'
      : activeSector === 'gaming'
        ? 'bg-[#A78BFA]'
        : 'bg-[#38BDF8]';

  return (
    <header className="sticky top-0 z-30 shrink-0 border-b border-[#202024] bg-[#0E0E10]/95 backdrop-blur-md">
      <div className="flex h-14 items-center justify-between gap-3 px-4 sm:px-6">
        {/* Left: Mobile Menu + Breadcrumb */}
        <div className="flex min-w-0 items-center gap-2.5">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label="Navigasyon menüsünü aç"
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#242428] bg-[#161618] text-[#B4B4BC] transition-colors hover:border-[#32323A] hover:text-[#FAFAFA] lg:hidden"
          >
            <Menu className="h-4 w-4" aria-hidden="true" />
          </button>

          <nav
            aria-label="Sayfa yolu"
            className="flex min-w-0 items-center gap-1.5 text-xs sm:text-[13px]"
          >
            <span className="hidden font-medium text-[#71717A] sm:inline">
              Kestrel
            </span>
            <ChevronRight
              className="hidden h-3.5 w-3.5 shrink-0 text-[#3F3F46] sm:inline"
              aria-hidden="true"
            />
            <span
              className={`inline-flex items-center gap-1.5 font-semibold whitespace-nowrap ${sectorTextAccent}`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${sectorDotBg}`}
                aria-hidden="true"
              />
              {SECTOR_LABELS[activeSector]}
            </span>
            <ChevronRight
              className="h-3.5 w-3.5 shrink-0 text-[#3F3F46]"
              aria-hidden="true"
            />
            <span className="truncate font-medium text-[#FAFAFA]">
              {TAB_LABELS[activeTab]}
            </span>
          </nav>
        </div>

        {/* Center: Global Search Input with ⌘K */}
        <div className="hidden max-w-md flex-1 md:block">
          <div className="relative">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-[#71717A]"
              aria-hidden="true"
            />
            <input
              ref={inputRef}
              type="search"
              value={localQuery}
              onChange={(e) => setLocalQuery(e.target.value)}
              placeholder="Sinyal, rakip veya PM çıkarımı ara..."
              aria-label="Sinyal, rakip veya PM çıkarımı ara"
              className="h-8.5 w-full rounded-lg border border-[#242428] bg-[#161618] pr-14 pl-8.5 text-xs text-[#FAFAFA] placeholder:text-[#71717A] transition-colors focus:border-[#32323A] focus:bg-[#1A1A1E] focus:outline-none"
            />
            {localQuery ? (
              <button
                type="button"
                onClick={() => {
                  setLocalQuery('');
                  onSearchChange('');
                }}
                aria-label="Aramayı temizle"
                className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-0.5 text-[#71717A] hover:text-[#FAFAFA]"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            ) : (
              <kbd className="pointer-events-none absolute top-1/2 right-2.5 -translate-y-1/2 rounded border border-[#2A2A30] bg-[#111114] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[#71717A]">
                ⌘K
              </kbd>
            )}
          </div>
        </div>

        {/* Right: Mobile Search Toggle + Critical Toggle + Data Source Pill */}
        <div className="flex shrink-0 items-center gap-2">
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
            className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border transition-colors md:hidden ${
              mobileSearchOpen || localQuery
                ? 'border-[#32323A] bg-[#1C1C20] text-[#FAFAFA]'
                : 'border-[#242428] bg-[#161618] text-[#B4B4BC] hover:border-[#32323A] hover:text-[#FAFAFA]'
            }`}
          >
            <Search className="h-3.5 w-3.5" aria-hidden="true" />
          </button>

          {activeTab === 'feed' && (
            <button
              type="button"
              aria-pressed={criticalOnly}
              onClick={onToggleCritical}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold transition-all whitespace-nowrap ${
                criticalOnly
                  ? 'pill-rose'
                  : 'border-[#242428] bg-[#161618] text-[#B4B4BC] hover:border-[#32323A] hover:text-[#FAFAFA]'
              }`}
            >
              <Flame
                className={`h-3 w-3 ${criticalOnly ? 'text-[#FB7185]' : 'text-[#71717A]'}`}
                aria-hidden="true"
              />
              <span className="hidden sm:inline">Sadece Kritik (4-5)</span>
              <span className="sm:hidden">Kritik</span>
            </button>
          )}

          <CompactSourcePill dataSource={dataSource} />
        </div>
      </div>

      {/* Expandable Mobile Search Bar */}
      {mobileSearchOpen && (
        <div className="border-t border-[#202024] px-4 py-2.5 md:hidden">
          <div className="relative">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-[#71717A]"
              aria-hidden="true"
            />
            <input
              ref={mobileInputRef}
              type="search"
              value={localQuery}
              onChange={(e) => setLocalQuery(e.target.value)}
              placeholder="Sinyal, rakip veya PM çıkarımı ara..."
              aria-label="Sinyal, rakip veya PM çıkarımı ara"
              className="h-9 w-full rounded-lg border border-[#242428] bg-[#161618] pr-9 pl-8.5 text-xs text-[#FAFAFA] placeholder:text-[#71717A] focus:border-[#32323A] focus:bg-[#1A1A1E] focus:outline-none"
            />
            {localQuery && (
              <button
                type="button"
                onClick={() => {
                  setLocalQuery('');
                  onSearchChange('');
                }}
                aria-label="Aramayı temizle"
                className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-0.5 text-[#71717A] hover:text-[#FAFAFA]"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  );
});

function CompactSourcePill({ dataSource }: { dataSource: DataSource | null }) {
  if (dataSource === 'supabase') {
    return (
      <span
        className="pill-emerald inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap"
        title="Veriler canlı Supabase veritabanından geliyor"
      >
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#22C55E] shadow-[0_0_8px_#22C55E]"
          aria-hidden="true"
        />
        Canlı
      </span>
    );
  }

  if (dataSource === 'local') {
    return (
      <span
        className="pill-emerald inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap"
        title="Veriler lokal AI analiz veritabanından geliyor"
      >
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#22C55E] shadow-[0_0_8px_#22C55E]"
          aria-hidden="true"
        />
        Lokal AI
      </span>
    );
  }

  if (dataSource === 'mock') {
    return (
      <span
        className="pill-amber inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap"
        title="Veriler örnek önizleme setinden geliyor"
      >
        <span
          className="h-1.5 w-1.5 rounded-full bg-[#F59E0B] shadow-[0_0_8px_#F59E0B]"
          aria-hidden="true"
        />
        Önizleme
      </span>
    );
  }

  return (
    <span className="pill-neutral inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium whitespace-nowrap">
      <span className="h-1.5 w-1.5 rounded-full bg-[#71717A]" aria-hidden="true" />
      Bağlanıyor
    </span>
  );
}
