import { memo, useId, useMemo } from 'react';
import { RotateCcw, X } from 'lucide-react';
import {
  TARGET_METRIC_LABELS,
  TARGET_METRIC_OPTIONS,
  getSignalColorHex,
  type SectorFilter,
} from '../lib/labels';
import type {
  CompanyOut,
  FeedQueryParams,
  Region,
  SignalType,
  StatsSummaryResponse,
  TargetMetric,
} from '../types/api';

interface FilterBarProps {
  activeSector: SectorFilter;
  filters: FeedQueryParams;
  companies: CompanyOut[];
  stats: StatsSummaryResponse | null;
  totalResults: number;
  loading: boolean;
  onChange: (next: FeedQueryParams) => void;
  onReset: () => void;
}

interface SignalPill {
  value?: SignalType;
  label: string;
}

const ALL_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
  { value: 'monetization', label: 'Gelir Modeli' },
  { value: 'pricing_change', label: 'Fiyat / Komisyon' },
  { value: 'regulatory', label: 'Regülasyon' },
  { value: 'market_move', label: 'Pazar Hamlesi' },
];

const FINTECH_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'pricing_change', label: 'Fiyat / Komisyon' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
  { value: 'regulatory', label: 'Regülasyon' },
  { value: 'market_move', label: 'Pazar Hamlesi' },
];

const GAMING_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'liveops', label: 'LiveOps' },
  { value: 'monetization', label: 'Gelir Modeli' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
  { value: 'market_move', label: 'Pazar Hamlesi' },
];

const MOBILE_APPS_PILLS: SignalPill[] = [
  { value: undefined, label: 'Tümü' },
  { value: 'monetization', label: 'Gelir Modeli' },
  { value: 'ux_friction', label: 'UX Sürtünmesi' },
  { value: 'pricing_change', label: 'Fiyat / Komisyon' },
  { value: 'feature_launch', label: 'Özellik Lansmanı' },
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
  stats,
  totalResults,
  loading,
  onChange,
  onReset,
}: FilterBarProps) {
  const metricId = useId();
  const signalPills =
    activeSector === 'all'
      ? ALL_PILLS
      : activeSector === 'fintech'
        ? FINTECH_PILLS
        : activeSector === 'gaming'
          ? GAMING_PILLS
          : MOBILE_APPS_PILLS;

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
      aria-label="Sinyal filtreleri"
      className="border-b border-[#E4DFD4] bg-[#F7F5F0] py-2.5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        {/* Left: Editorial Topic Tags */}
        <div
          role="group"
          aria-label="Sinyal kategorisi"
          className="flex flex-wrap items-center gap-1.5"
        >
          <span className="mr-1 hidden text-[11px] font-semibold tracking-[0.06em] text-[#78736A] uppercase sm:inline">
            Konular:
          </span>
          {signalPills.map((pill) => {
            const isActive = filters.signal_type === pill.value;
            const dotColor = pill.value ? getSignalColorHex(pill.value) : null;
            const count = pill.value
              ? (stats?.by_signal_type[pill.value] ?? 0)
              : null;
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
                className={`inline-flex items-center gap-1.5 rounded-sm border px-2.5 py-1 text-[11.5px] font-semibold transition-colors ${
                  isActive
                    ? 'border-[#141413] bg-[#141413] text-[#FAF8F4]'
                    : 'border-[#DDD7CA] bg-white text-[#3A3833] hover:border-[#141413] hover:text-[#141413]'
                }`}
              >
                {dotColor && (
                  <span
                    className="h-1.5 w-1.5 rounded-full"
                    style={{
                      backgroundColor: isActive ? '#FAF8F4' : dotColor,
                    }}
                    aria-hidden="true"
                  />
                )}
                <span>{pill.label}</span>
                {count !== null && count > 0 && (
                  <span
                    className={`font-mono-tabular text-[10px] ${
                      isActive ? 'text-[#FAF8F4]/75' : 'text-[#78736A]'
                    }`}
                  >
                    {count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Right: Active Company Chip, Region, AARRR, Reset, Count */}
        <div className="flex flex-wrap items-center gap-2">
          {activeCompanyName && (
            <span className="inline-flex items-center gap-1.5 rounded-sm border border-[#B91C1C]/30 bg-[#FEF2F2] px-2.5 py-1 text-[11.5px] font-bold text-[#991B1B]">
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
                className="rounded p-0.5 text-[#991B1B] hover:bg-[#FECACA]/60"
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </span>
          )}

          {/* Region Toggle */}
          <div
            role="group"
            aria-label="Bölge filtresi"
            className="inline-flex items-center rounded-sm border border-[#DDD7CA] bg-white p-0.5"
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
                  className={`rounded-[2px] px-2 py-0.5 text-[11px] font-semibold transition-colors ${
                    active
                      ? 'bg-[#141413] text-[#FAF8F4]'
                      : 'text-[#5C5851] hover:text-[#141413]'
                  }`}
                >
                  {option.label}
                </button>
              );
            })}
          </div>

          {/* AARRR Target Metric Select */}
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
              className="h-7.5 rounded-sm border border-[#DDD7CA] bg-white px-2 text-[11.5px] font-medium text-[#3A3833] transition-colors hover:border-[#141413] focus:border-[#141413] focus:outline-none"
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
              className="inline-flex h-7.5 items-center gap-1 rounded-sm border border-[#DDD7CA] bg-white px-2 text-[11.5px] font-semibold text-[#5C5851] transition-colors hover:border-[#141413] hover:text-[#141413]"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              <span>Sıfırla</span>
            </button>
          )}

          <p
            aria-live="polite"
            className="pl-0.5 font-mono-tabular text-[11px] font-medium text-[#6E6A63]"
          >
            {loading ? 'Yükleniyor...' : `${totalResults} haber`}
          </p>
        </div>
      </div>
    </section>
  );
});
