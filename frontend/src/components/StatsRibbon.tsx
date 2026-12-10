import { memo } from 'react';
import { AlertTriangle, Flame, Signal } from 'lucide-react';
import {
  SIGNAL_TYPE_LABELS,
  getSectorBadgeClass,
  getSignalColorHex,
} from '../lib/labels';
import type { Sector, SignalType, StatsSummaryResponse } from '../types/api';

interface StatsRibbonProps {
  stats: StatsSummaryResponse | null;
  loading: boolean;
  activeSector: Sector;
  selectedSignalType?: SignalType;
  onSelectSignalType: (signalType?: SignalType) => void;
}

export const StatsRibbon = memo(function StatsRibbon({
  stats,
  loading,
  activeSector,
  selectedSignalType,
  onSelectSignalType,
}: StatsRibbonProps) {
  if (loading && !stats) {
    return (
      <section
        aria-label="Özet metrikler"
        className="grid grid-cols-1 gap-4 lg:grid-cols-12"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 lg:col-span-7">
          {[0, 1, 2].map((idx) => (
            <div
              key={idx}
              className="dot-grid-card h-32 animate-pulse rounded-xl border border-carbon p-5"
            >
              <div className="h-3 w-24 rounded bg-[#222227]" />
              <div className="mt-4 h-8 w-16 rounded bg-[#222227]" />
            </div>
          ))}
        </div>
        <div className="dot-grid-card h-32 animate-pulse rounded-xl border border-carbon p-5 lg:col-span-5" />
      </section>
    );
  }

  const totalInsights = stats?.total_insights ?? 0;
  const highImpactCount = stats?.high_impact_count ?? 0;
  const anomalyCount = stats?.anomaly_count ?? 0;
  const criticalRatio =
    totalInsights > 0 ? Math.round((highImpactCount / totalInsights) * 100) : 0;
  const filledSegments = Math.round((criticalRatio / 100) * 10);
  const sectorBadgeClass = getSectorBadgeClass(activeSector);
  const hasAnomalies = anomalyCount > 0;

  const signalEntries = Object.entries(stats?.by_signal_type ?? {})
    .filter(([, count]) => count > 0)
    .sort(([, a], [, b]) => b - a);
  const totalSignalMix = signalEntries.reduce((sum, [, count]) => sum + count, 0);

  return (
    <section
      aria-label="Özet metrikler ve sinyal dağılımı"
      className="grid grid-cols-1 gap-4 lg:grid-cols-12"
    >
      {/* Left 7 cols: 3 Dot-Grid KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 lg:col-span-7">
        {/* KPI 1: 7 Günlük Sinyal */}
        <article className="dot-grid-card isolated-panel flex flex-col justify-between rounded-xl border border-carbon p-5 transition-colors hover:border-carbon-strong">
          <div className="flex items-start justify-between gap-2">
            <p className="text-[11px] font-semibold tracking-[0.08em] text-muted-ink uppercase">
              7 Günlük Sinyal
            </p>
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${sectorBadgeClass}`}
            >
              <Signal className="h-4 w-4" aria-hidden="true" />
            </span>
          </div>

          <div className="mt-4">
            <p className="text-[30px] leading-none font-bold tracking-tight text-ink tabular-nums">
              {stats ? totalInsights : '—'}
            </p>
            <p className="mt-2 truncate text-[11px] text-muted-ink">
              {stats?.top_companies[0]
                ? `En aktif: ${stats.top_companies[0].name} (${stats.top_companies[0].count})`
                : 'Seçili dikeydeki son sinyaller'}
            </p>
          </div>
        </article>

        {/* KPI 2: Kritik Etki (4-5) with segmented mini bar */}
        <article className="dot-grid-card isolated-panel flex flex-col justify-between rounded-xl border border-carbon p-5 transition-colors hover:border-carbon-strong">
          <div className="flex items-start justify-between gap-2">
            <p className="text-[11px] font-semibold tracking-[0.08em] text-muted-ink uppercase">
              Kritik Etki (4-5)
            </p>
            <span className="pill-amber flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border">
              <Flame className="h-4 w-4" aria-hidden="true" />
            </span>
          </div>

          <div className="mt-4">
            <div className="flex items-baseline justify-between gap-2">
              <p className="text-[30px] leading-none font-bold tracking-tight text-ink tabular-nums">
                {stats ? highImpactCount : '—'}
              </p>
              <span className="font-mono text-[11px] font-semibold text-[#FBBF24] tabular-nums">
                %{criticalRatio}
              </span>
            </div>

            <div
              className="mt-2.5 grid grid-cols-10 gap-1"
              aria-label={`Kritik etki oranı yüzde ${criticalRatio}`}
            >
              {Array.from({ length: 10 }, (_, idx) => {
                const active = idx < filledSegments;
                return (
                  <span
                    key={idx}
                    className={`h-1.5 rounded-[2px] ${
                      active
                        ? 'bg-[#F59E0B] shadow-[0_0_6px_rgba(245,158,11,0.45)]'
                        : 'bg-[#242428]'
                    }`}
                  />
                );
              })}
            </div>
          </div>
        </article>

        {/* KPI 3: Sürüm / Puan Anomalisi */}
        <article className="dot-grid-card isolated-panel flex flex-col justify-between rounded-xl border border-carbon p-5 transition-colors hover:border-carbon-strong">
          <div className="flex items-start justify-between gap-2">
            <p className="text-[11px] font-semibold tracking-[0.08em] text-muted-ink uppercase">
              Sürüm / Puan Anomalisi
            </p>
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${
                hasAnomalies ? 'pill-rose' : 'pill-neutral'
              }`}
            >
              <AlertTriangle className="h-4 w-4" aria-hidden="true" />
            </span>
          </div>

          <div className="mt-4">
            <p
              className={`text-[30px] leading-none font-bold tracking-tight tabular-nums ${
                hasAnomalies ? 'text-[#FB7185]' : 'text-ink'
              }`}
            >
              {stats ? anomalyCount : '—'}
            </p>
            <p className="mt-2 truncate text-[11px] text-muted-ink">
              Mağaza puanı veya sürüm sapması
            </p>
          </div>
        </article>
      </div>

      {/* Right 5 cols: Signal Mix Panel */}
      <article className="dot-grid-card isolated-panel flex flex-col justify-between rounded-xl border border-carbon p-5 lg:col-span-5">
        <div className="flex items-center justify-between gap-2">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.08em] text-muted-ink uppercase">
              Sinyal Dağılımı
            </p>
            <p className="mt-0.5 text-xs text-body">
              Kategoriye tıklayarak akışı filtreleyin
            </p>
          </div>
          <span className="rounded-md border border-[#242428] bg-[#111114] px-2 py-0.5 font-mono text-[11px] font-semibold text-ink tabular-nums">
            {totalSignalMix} sinyal
          </span>
        </div>

        {/* Segmented Horizontal Bar */}
        <div className="mt-4">
          {totalSignalMix > 0 ? (
            <div className="flex h-2.5 w-full gap-1 overflow-hidden rounded-full bg-[#111114] p-0.5 ring-1 ring-[#242428]">
              {signalEntries.map(([signalType, count]) => {
                const widthPct = Math.max(
                  4,
                  Math.round((count / totalSignalMix) * 100),
                );
                const color = getSignalColorHex(signalType);
                const isSelected = selectedSignalType === signalType;
                const isDimmed =
                  Boolean(selectedSignalType) && !isSelected;
                return (
                  <button
                    key={signalType}
                    type="button"
                    onClick={() =>
                      onSelectSignalType(
                        isSelected ? undefined : (signalType as SignalType),
                      )
                    }
                    title={`${SIGNAL_TYPE_LABELS[signalType as SignalType] ?? signalType}: ${count}`}
                    aria-label={`${SIGNAL_TYPE_LABELS[signalType as SignalType] ?? signalType}: ${count} sinyal`}
                    className={`h-full rounded-full transition-opacity ${
                      isDimmed ? 'opacity-30 hover:opacity-75' : 'opacity-100'
                    }`}
                    style={{
                      width: `${widthPct}%`,
                      backgroundColor: color,
                      boxShadow: `0 0 10px -2px ${color}`,
                    }}
                  />
                );
              })}
            </div>
          ) : (
            <div className="h-2.5 w-full rounded-full bg-[#1B1B1F]" />
          )}

          {/* Interactive Legend */}
          {signalEntries.length > 0 ? (
            <div className="mt-3.5 flex flex-wrap gap-1.5">
              {signalEntries.map(([signalType, count]) => {
                const typedSignal = signalType as SignalType;
                const isSelected = selectedSignalType === typedSignal;
                const color = getSignalColorHex(signalType);
                return (
                  <button
                    key={signalType}
                    type="button"
                    aria-pressed={isSelected}
                    onClick={() =>
                      onSelectSignalType(isSelected ? undefined : typedSignal)
                    }
                    className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium transition-colors ${
                      isSelected
                        ? 'border-[#3A3A44] bg-[#222228] text-ink'
                        : 'border-[#242428] bg-[#111114] text-body hover:border-[#32323A] hover:text-ink'
                    }`}
                  >
                    <span
                      className="h-2 w-2 shrink-0 rounded-full"
                      style={{
                        backgroundColor: color,
                        boxShadow: `0 0 6px ${color}`,
                      }}
                      aria-hidden="true"
                    />
                    <span>{SIGNAL_TYPE_LABELS[typedSignal] ?? signalType}</span>
                    <span className="font-mono text-[10px] text-muted-ink tabular-nums">
                      {count}
                    </span>
                  </button>
                );
              })}
            </div>
          ) : (
            <p className="mt-3 text-xs text-muted-ink">
              Henüz sinyal dağılım verisi yok.
            </p>
          )}
        </div>
      </article>
    </section>
  );
});
