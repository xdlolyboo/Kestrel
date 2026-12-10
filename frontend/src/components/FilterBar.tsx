import { memo, useId, useMemo } from 'react';
import { RotateCcw, X } from 'lucide-react';
import {
  TARGET_METRIC_LABELS,
  TARGET_METRIC_OPTIONS,
  getSignalColorHex,
} from '../lib/labels';
import type {
  CompanyOut,
  FeedQueryParams,
  Region,
  Sector,
  SignalType,
  TargetMetric,
} from '../types/api';

interface FilterBarProps {
  activeSector: Sector;
  filters: FeedQueryParams;
  companies: CompanyOut[];
  totalResults: number;
  loading: boolean;
  onChange: (next: FeedQueryParams) => void;
  onReset: () => void;
}

interface SignalPill {
  value?: SignalType;
  label: string;
}

const FINTECH_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
  { value: 'pricing_change', label: 'Fiyat / Komisyon' },
  { value: 'regulatory', label: 'Regülasyon' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'market_move', label: 'Pazar Hamlesi' },
];

const GAMING_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'liveops', label: 'LiveOps' },
  { value: 'monetization', label: 'Gelir Modeli' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'market_move', label: 'Pazar Hamlesi' },
];

const MOBILE_APPS_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
  { value: 'monetization', label: 'Gelir Modeli' },
  { value: 'pricing_change', label: 'Fiyat / Komisyon' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'market_move', label: 'Pazar Hamlesi' },
];

const REGION_OPTIONS: Array<{ value: Region | 'all'; label: string }> = [
  { value: 'all', label: 'Tümü' },
  { value: 'tr', label: 'TR' },
  { value: 'global', label: 'Global' },
];

export const FilterBar = memo(function FilterBar({
  activeSector,
  filters,
  companies,
  totalResults,
  loading,
  onChange,
  onReset,
}: FilterBarProps) {
  const metricId = useId();
  const signalPills =
    activeSector === 'fintech'
      ? FINTECH_PILLS
      : activeSector === 'gaming'
        ? GAMING_PILLS
        : MOBILE_APPS_PILLS;
  const activePillClass =
    activeSector === 'fintech'
      ? 'border-[#22C55E]/40 bg-[#22C55E]/12 text-[#FAFAFA]'
      : activeSector === 'gaming'
        ? 'border-[#818CF8]/40 bg-[#818CF8]/14 text-[#FAFAFA]'
        : 'border-[#38BDF8]/40 bg-[#38BDF8]/12 text-[#FAFAFA]';

  const activeCompanyName = useMemo(() => {
    if (!filters.company) return null;
    return (
      companies.find((c) => c.slug === filters.company)?.name ?? filters.company
    );
  }, [companies, filters.company]);

  const hasActiveFilters = Boolean(
    filters.region ||
      filters.company ||
      filters.signal_type ||
      filters.target_metric ||
      filters.min_impact ||
      filters.q,
  );

  return (
    <section
      aria-label="İstihbarat filtreleri"
      className="surface-card rounded-xl border border-carbon px-3.5 py-2.5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        {/* Left: Sector-tailored Signal Pills */}
        <div
          role="group"
          aria-label="Sinyal türü filtresi"
          className="flex flex-wrap items-center gap-1.5"
        >
          {signalPills.map((pill) => {
            const isActive = filters.signal_type === pill.value;
            const dotColor = pill.value ? getSignalColorHex(pill.value) : null;
            return (
              <button
                key={pill.label}
                type="button"
                aria-pressed={isActive}
                onClick={() =>
                  onChange({
                    ...filters,
                    signal_type: pill.value,
                    offset: 0,
                  })
                }
                className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                  isActive
                    ? activePillClass
                    : 'border-[#242428] bg-[#111114] text-body hover:border-[#32323A] hover:text-ink'
                }`}
              >
                {dotColor && (
                  <span
                    className="h-1.5 w-1.5 rounded-full"
                    style={{ backgroundColor: dotColor }}
                    aria-hidden="true"
                  />
                )}
                <span>{pill.label}</span>
              </button>
            );
          })}
        </div>

        {/* Right: AARRR Select, Region Pills, Company Chip, Reset & Count */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Active Company Chip (selected from Sidebar) */}
          {activeCompanyName && (
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-[#32323A] bg-[#1C1C20] px-2.5 py-1 text-xs font-semibold text-ink">
              <span className="text-[10px] text-muted-ink uppercase">Rakip:</span>
              <span>{activeCompanyName}</span>
              <button
                type="button"
                onClick={() =>
                  onChange({
                    ...filters,
                    company: undefined,
                    offset: 0,
                  })
                }
                aria-label={`${activeCompanyName} filtresini kaldır`}
                className="rounded p-0.5 text-muted-ink transition-colors hover:text-ink"
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </span>
          )}

          {/* Region Pills */}
          <div
            role="group"
            aria-label="Bölge filtresi"
            className="inline-flex items-center rounded-lg border border-[#242428] bg-[#111114] p-0.5"
          >
            {REGION_OPTIONS.map((option) => {
              const active = (filters.region ?? 'all') === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  aria-pressed={active}
                  onClick={() =>
                    onChange({
                      ...filters,
                      region: option.value === 'all' ? undefined : option.value,
                      offset: 0,
                    })
                  }
                  className={`rounded-md px-2.5 py-1 text-[11px] font-semibold transition-colors ${
                    active
                      ? 'bg-[#1F1F25] text-[#FAFAFA]'
                      : 'text-[#71717A] hover:text-[#FAFAFA]'
                  }`}
                >
                  {option.label}
                </button>
              );
            })}
          </div>

          {/* Compact AARRR Select */}
          <div className="flex items-center">
            <label htmlFor={metricId} className="sr-only">
              AARRR Hedef Metrik
            </label>
            <select
              id={metricId}
              value={filters.target_metric ?? ''}
              onChange={(e) =>
                onChange({
                  ...filters,
                  target_metric: (e.target.value as TargetMetric) || undefined,
                  offset: 0,
                })
              }
              className="h-8 rounded-lg border border-[#242428] bg-[#111114] px-2.5 text-xs font-medium text-body transition-colors hover:border-[#32323A] focus:border-[#32323A] focus:text-ink focus:outline-none"
            >
              <option value="">AARRR: Tümü</option>
              {TARGET_METRIC_OPTIONS.map((metric) => (
                <option key={metric} value={metric}>
                  {TARGET_METRIC_LABELS[metric]}
                </option>
              ))}
            </select>
          </div>

          {hasActiveFilters && (
            <button
              type="button"
              onClick={onReset}
              className="inline-flex h-8 items-center gap-1 rounded-lg border border-[#242428] bg-[#111114] px-2.5 text-xs font-semibold text-body transition-colors hover:border-[#32323A] hover:text-ink"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              <span>Sıfırla</span>
            </button>
          )}

          <p
            aria-live="polite"
            className="pl-1 font-mono text-[11px] font-medium text-muted-ink tabular-nums"
          >
            {loading ? 'Güncelleniyor...' : `${totalResults} sinyal`}
          </p>
        </div>
      </div>
    </section>
  );
});
