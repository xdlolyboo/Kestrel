import { memo, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  ExternalLink,
  Package,
  Smartphone,
  Star,
  TrendingUp,
  X,
} from 'lucide-react';
import { fetchCompanySnapshots } from '../lib/api';
import { getCompanyBrandBadge } from '../lib/artwork';
import {
  BUSINESS_MODEL_LABELS,
  REGION_LABELS,
  SECTOR_LABELS,
  SIGNAL_TYPE_LABELS,
  STORE_LABELS,
  formatCompactDate,
  formatDateTime,
  getSectorBadgeClass,
  getSignalBadgeClass,
} from '../lib/labels';
import type {
  CompanySnapshotsResponse,
  InsightOut,
  StoreSnapshotOut,
} from '../types/api';

interface CompanyDrawerProps {
  slug: string | null;
  onClose: () => void;
  onOpenInsight?: (insight: InsightOut) => void;
}

export const CompanyDrawer = memo(function CompanyDrawer({
  slug,
  onClose,
  onOpenInsight,
}: CompanyDrawerProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [data, setData] = useState<CompanySnapshotsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedSeriesKey, setSelectedSeriesKey] = useState<string>('');

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (slug) {
      if (!dialog.open) {
        dialog.showModal();
      }
    } else if (dialog.open) {
      dialog.close();
    }
  }, [slug]);

  // Safari fallback for declarative light-dismiss (<dialog closedby="any">)
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || 'closedBy' in HTMLDialogElement.prototype) return;

    const handleBackdropClick = (event: MouseEvent) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      const insideDialogBox =
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width;
      if (!insideDialogBox) {
        dialog.close();
      }
    };

    dialog.addEventListener('click', handleBackdropClick);
    return () => dialog.removeEventListener('click', handleBackdropClick);
  }, []);

  useEffect(() => {
    if (!slug) {
      setData(null);
      setError(null);
      return;
    }

    const controller = new AbortController();
    setData(null);
    setLoading(true);
    setError(null);
    setSelectedSeriesKey('');

    fetchCompanySnapshots(slug, 30, controller.signal)
      .then((res) => {
        setData(res);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setError(
          err instanceof Error
            ? err.message
            : 'Şirket verileri yüklenirken hata oluştu.',
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [slug]);

  const seriesGroups = useMemo(() => {
    if (!data?.snapshots.length) return [];
    const map = new Map<
      string,
      { key: string; label: string; items: StoreSnapshotOut[] }
    >();

    const sorted = [...data.snapshots].sort(
      (a, b) =>
        new Date(a.captured_at).getTime() - new Date(b.captured_at).getTime(),
    );

    for (const snap of sorted) {
      const key = `${snap.store}::${snap.app_identifier}`;
      const existing = map.get(key);
      const label = `${snap.app_name} (${STORE_LABELS[snap.store] ?? snap.store})`;
      if (existing) {
        existing.items.push(snap);
      } else {
        map.set(key, { key, label, items: [snap] });
      }
    }

    return Array.from(map.values()).sort(
      (a, b) => b.items.length - a.items.length,
    );
  }, [data]);

  const activeSeries = useMemo(() => {
    if (!seriesGroups.length) return null;
    return (
      seriesGroups.find((g) => g.key === selectedSeriesKey) ?? seriesGroups[0]
    );
  }, [seriesGroups, selectedSeriesKey]);

  const releaseLog = useMemo(() => {
    if (!data?.snapshots.length) return [];
    const sortedDesc = [...data.snapshots].sort(
      (a, b) =>
        new Date(b.captured_at).getTime() - new Date(a.captured_at).getTime(),
    );
    const seen = new Set<string>();
    const entries: StoreSnapshotOut[] = [];
    for (const snap of sortedDesc) {
      if (!snap.version && !snap.release_notes) continue;
      const dedupKey = `${snap.store}:${snap.app_identifier}:${snap.version}`;
      if (seen.has(dedupKey)) continue;
      seen.add(dedupKey);
      entries.push(snap);
      if (entries.length >= 10) break;
    }
    return entries;
  }, [data]);

  const brandBadge = data?.company
    ? getCompanyBrandBadge(data.company.slug, data.company.name)
    : slug
      ? getCompanyBrandBadge(slug, slug)
      : null;

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="company-drawer-title"
      onClose={onClose}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="pm-drawer"
      {...({ closedby: 'any' } as Record<string, string>)}
    >
      <div className="flex h-full flex-col bg-[#F7F5F0] text-[#141413]">
        {/* Sticky Drawer Header */}
        <div className="flex items-start justify-between gap-4 border-b border-[#DFD9CC] bg-[#FAF8F4] px-5 py-4">
          <div className="flex min-w-0 items-start gap-3">
            {brandBadge && (
              <span
                className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-[4px] font-display text-xs font-extrabold"
                style={{
                  backgroundColor: brandBadge.bg,
                  color: brandBadge.text,
                }}
                aria-hidden="true"
              >
                {brandBadge.monogram}
              </span>
            )}
            <div className="min-w-0">
              <h2
                id="company-drawer-title"
                className="truncate font-display text-lg font-extrabold tracking-tight text-[#141413]"
              >
                {data?.company.name ?? (slug ? slug.toUpperCase() : 'Şirket Profili')}
              </h2>
              {data?.company && (
                <div className="mt-1 flex flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-flex items-center rounded-[2px] border px-1.5 py-0.5 text-[10.5px] font-bold uppercase ${getSectorBadgeClass(data.company.sector)}`}
                  >
                    {SECTOR_LABELS[data.company.sector]}
                  </span>
                  <span className="tag-stone inline-flex items-center rounded-[2px] border px-1.5 py-0.5 text-[10.5px] font-semibold">
                    {REGION_LABELS[data.company.region]}
                  </span>
                  <span className="tag-stone inline-flex items-center rounded-[2px] border px-1.5 py-0.5 text-[10.5px] font-semibold">
                    {BUSINESS_MODEL_LABELS[data.company.business_model]}
                  </span>
                  <span
                    className={`inline-flex items-center rounded-[2px] border px-1.5 py-0.5 text-[10.5px] font-bold ${
                      data.company.enabled ? 'tag-emerald' : 'tag-stone'
                    }`}
                  >
                    {data.company.enabled ? 'Aktif Takipte' : 'Pasif'}
                  </span>
                </div>
              )}
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Şirket profilini kapat"
            className="rounded-sm border border-[#D8D2C5] bg-white p-1.5 text-[#5C5851] transition-colors hover:border-[#141413] hover:text-[#141413]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        {/* Scrollable Drawer Body */}
        <div className="flex-1 space-y-6 overflow-y-auto px-5 py-5">
          {loading && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {[0, 1, 2, 3].map((i) => (
                  <div
                    key={i}
                    className="h-18 animate-pulse rounded-[3px] border border-[#E4DFD4] bg-white"
                  />
                ))}
              </div>
              <div className="h-56 animate-pulse rounded-[3px] border border-[#E4DFD4] bg-white" />
              <div className="h-36 animate-pulse rounded-[3px] border border-[#E4DFD4] bg-white" />
            </div>
          )}

          {error && !loading && (
            <div className="takeaway-note-crimson flex items-start gap-3 rounded-[3px] p-4 text-sm text-[#141413]">
              <AlertCircle
                className="mt-0.5 h-5 w-5 shrink-0 text-[#B91C1C]"
                aria-hidden="true"
              />
              <div>
                <p className="font-bold">Veri alınamadı</p>
                <p className="mt-0.5 text-xs text-[#5C5851]">{error}</p>
              </div>
            </div>
          )}

          {data && !loading && (
            <>
              {/* Quick KPI Strip */}
              <div className="grid grid-cols-2 gap-px overflow-hidden rounded-[3px] border border-[#DFD9CC] bg-[#DFD9CC] sm:grid-cols-4">
                <div className="bg-white p-3">
                  <p className="text-[10px] font-bold tracking-wider text-[#78736A] uppercase">
                    Son Sürüm
                  </p>
                  <p className="mt-1.5 truncate font-mono-tabular text-sm font-bold text-[#141413]">
                    {data.company.latest_version ?? '—'}
                  </p>
                </div>
                <div className="bg-white p-3">
                  <p className="text-[10px] font-bold tracking-wider text-[#78736A] uppercase">
                    Mağaza Puanı
                  </p>
                  <p className="mt-1.5 flex items-center gap-1 font-mono-tabular text-sm font-bold text-[#141413]">
                    {data.company.latest_rating !== null ? (
                      <>
                        <Star
                          className="h-3.5 w-3.5 fill-[#C27803] text-[#C27803]"
                          aria-hidden="true"
                        />
                        {data.company.latest_rating.toFixed(2)}
                      </>
                    ) : (
                      '—'
                    )}
                  </p>
                </div>
                <div className="bg-white p-3">
                  <p className="text-[10px] font-bold tracking-wider text-[#78736A] uppercase">
                    Sıralama
                  </p>
                  <p className="mt-1.5 font-mono-tabular text-sm font-bold text-[#141413]">
                    {data.company.latest_chart_rank !== null
                      ? `#${data.company.latest_chart_rank}`
                      : '—'}
                  </p>
                </div>
                <div className="bg-white p-3">
                  <p className="text-[10px] font-bold tracking-wider text-[#78736A] uppercase">
                    Toplam Sinyal
                  </p>
                  <p className="mt-1.5 font-mono-tabular text-sm font-bold text-[#B91C1C]">
                    {data.company.insight_count}
                  </p>
                </div>
              </div>

              {/* Active Apps */}
              <section aria-label="Takip edilen uygulamalar">
                <h3 className="section-rule-heading editorial-kicker text-[#5C5851]">
                  <Smartphone className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>İzlenen Uygulamalar ({data.company.apps.length})</span>
                </h3>
                {data.company.apps.length > 0 ? (
                  <div className="mt-2.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    {data.company.apps.map((app, idx) => (
                      <div
                        key={`${app.name}-${idx}`}
                        className="rounded-[3px] border border-[#E4DFD4] bg-white p-3 text-xs"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-bold text-[#141413]">
                            {app.name}
                          </span>
                          {app.country && (
                            <span className="tag-stone rounded-[2px] border px-1.5 py-0.5 text-[10px] font-bold uppercase">
                              {app.country}
                            </span>
                          )}
                        </div>
                        <div className="mt-1.5 space-y-0.5 text-[11px] text-[#6E6A63]">
                          {app.play_store_id && (
                            <p className="truncate font-mono-tabular">
                              Play: {app.play_store_id}
                            </p>
                          )}
                          {app.app_store_id && (
                            <p className="truncate font-mono-tabular">
                              iOS: {app.app_store_id}
                            </p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-[#78736A]">
                    Kayıtlı mobil uygulama yapılandırması bulunmuyor.
                  </p>
                )}
              </section>

              {/* Dual SVG Trend Chart */}
              <section aria-label="Mağaza puan ve sıralama trendi">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="section-rule-heading editorial-kicker text-[#5C5851]">
                    <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Puan &amp; Sıralama Trendi (30 Gün)</span>
                  </h3>

                  {seriesGroups.length > 1 && activeSeries && (
                    <select
                      aria-label="Uygulama mağaza serisi seç"
                      value={activeSeries.key}
                      onChange={(e) => setSelectedSeriesKey(e.target.value)}
                      className="rounded-[3px] border border-[#D8D2C5] bg-white px-2.5 py-1 text-xs text-[#141413]"
                    >
                      {seriesGroups.map((group) => (
                        <option key={group.key} value={group.key}>
                          {group.label}
                        </option>
                      ))}
                    </select>
                  )}
                </div>

                <div className="isolated-panel mt-2.5 rounded-[3px] border border-[#E4DFD4] bg-white p-4">
                  {activeSeries ? (
                    <DualTrendChart snapshots={activeSeries.items} />
                  ) : (
                    <p className="py-8 text-center text-xs text-[#78736A]">
                      Bu şirket için henüz mağaza anlık görüntüsü kaydedilmemiş.
                    </p>
                  )}
                </div>
              </section>

              {/* Version Release Log */}
              <section aria-label="Sürüm geçmişi">
                <h3 className="section-rule-heading editorial-kicker text-[#5C5851]">
                  <Package className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Sürüm &amp; Mağaza Notları</span>
                </h3>
                {releaseLog.length > 0 ? (
                  <div className="isolated-panel mt-2.5 divide-y divide-[#ECE7DD] rounded-[3px] border border-[#E4DFD4] bg-white">
                    {releaseLog.map((snap) => (
                      <div key={snap.id} className="p-3.5 text-xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="rounded-[2px] border border-[#DDD7CA] bg-[#F7F5F0] px-2 py-0.5 font-mono-tabular text-[11px] font-bold text-[#141413]">
                              {snap.version || 'Sürüm Yok'}
                            </span>
                            <span className="font-bold text-[#141413]">
                              {snap.app_name}
                            </span>
                            <span className="tag-stone rounded-[2px] border px-1.5 py-0.5 text-[10.5px]">
                              {STORE_LABELS[snap.store] ?? snap.store}
                            </span>
                          </div>
                          <time
                            dateTime={snap.captured_at}
                            className="font-mono-tabular text-[#78736A]"
                          >
                            {formatDateTime(snap.captured_at)}
                          </time>
                        </div>
                        {snap.release_notes && (
                          <p className="mt-2 whitespace-pre-line leading-relaxed text-[#3A3833]">
                            {snap.release_notes}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-[#78736A]">
                    Kayıtlı sürüm notu bulunmuyor.
                  </p>
                )}
              </section>

              {/* Recent Insights */}
              <section aria-label="Şirkete ait son sinyaller">
                <h3 className="section-rule-heading editorial-kicker text-[#5C5851]">
                  Son İstihbarat Sinyalleri ({data.recent_insights.length})
                </h3>
                {data.recent_insights.length > 0 ? (
                  <div className="mt-2.5 space-y-2.5">
                    {data.recent_insights.map((item) => (
                      <div
                        key={item.id}
                        className="rounded-[3px] border border-[#E4DFD4] bg-white p-3.5 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span
                            className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 text-[10px] font-bold uppercase ${getSignalBadgeClass(item.signal_type)}`}
                          >
                            {SIGNAL_TYPE_LABELS[item.signal_type]}
                          </span>
                          <div className="flex items-center gap-2 font-mono-tabular text-[#78736A]">
                            <span className="font-bold text-[#B91C1C]">
                              Etki {item.impact_score}/5
                            </span>
                            <span aria-hidden="true">·</span>
                            <time dateTime={item.created_at}>
                              {formatDateTime(item.created_at)}
                            </time>
                          </div>
                        </div>

                        {onOpenInsight ? (
                          <button
                            type="button"
                            onClick={() => onOpenInsight(item)}
                            className="mt-2 block text-left font-display text-sm font-bold text-[#141413] hover:text-[#B91C1C]"
                          >
                            {item.title}
                          </button>
                        ) : (
                          <p className="mt-2 font-display text-sm font-bold text-[#141413]">
                            {item.title}
                          </p>
                        )}

                        <p className="mt-1 leading-relaxed text-[#5C5851]">
                          {item.pm_takeaway}
                        </p>
                        {item.evidence_snippets[0]?.url && (
                          <a
                            href={item.evidence_snippets[0].url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-2 inline-flex items-center gap-1 font-bold text-[#B91C1C] hover:underline"
                          >
                            <span>Kanıtı gör</span>
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-[#78736A]">
                    Bu şirket için henüz üretilmiş içgörü bulunmuyor.
                  </p>
                )}
              </section>
            </>
          )}
        </div>
      </div>
    </dialog>
  );
});

interface DualTrendChartProps {
  snapshots: StoreSnapshotOut[];
}

function DualTrendChart({ snapshots }: DualTrendChartProps) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const ratingPoints = snapshots
    .map((s, i) => ({ idx: i, val: s.avg_rating }))
    .filter((p): p is { idx: number; val: number } => p.val !== null);

  const rankPoints = snapshots
    .map((s, i) => ({ idx: i, val: s.chart_rank }))
    .filter((p): p is { idx: number; val: number } => p.val !== null);

  if (
    snapshots.length === 0 ||
    (ratingPoints.length === 0 && rankPoints.length === 0)
  ) {
    return (
      <p className="py-8 text-center text-xs text-[#78736A]">
        Grafik için yeterli puan veya sıralama verisi bulunmuyor.
      </p>
    );
  }

  const width = 560;
  const height = 210;
  const padLeft = 40;
  const padRight = 40;
  const padTop = 18;
  const padBottom = 30;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const getX = (idx: number) => {
    if (snapshots.length === 1) return padLeft + plotW / 2;
    return padLeft + (idx / (snapshots.length - 1)) * plotW;
  };

  const ratingVals = ratingPoints.map((p) => p.val);
  const rawMinR = ratingVals.length ? Math.min(...ratingVals) : 3.5;
  const rawMaxR = ratingVals.length ? Math.max(...ratingVals) : 5.0;
  const minR = Math.max(1, Math.floor((rawMinR - 0.15) * 10) / 10);
  const maxR = Math.min(5, Math.ceil((rawMaxR + 0.15) * 10) / 10);
  const spanR = Math.max(0.2, maxR - minR);
  const getRatingY = (val: number) =>
    padTop + plotH - ((val - minR) / spanR) * plotH;

  const rankVals = rankPoints.map((p) => p.val);
  const minRank = rankVals.length ? Math.max(1, Math.min(...rankVals) - 2) : 1;
  const maxRank = rankVals.length ? Math.max(...rankVals) + 2 : 50;
  const spanRank = Math.max(5, maxRank - minRank);
  const getRankY = (val: number) =>
    padTop + ((val - minRank) / spanRank) * plotH;

  const ratingPath = ratingPoints
    .map(
      (p, i) =>
        `${i === 0 ? 'M' : 'L'} ${getX(p.idx).toFixed(1)} ${getRatingY(p.val).toFixed(1)}`,
    )
    .join(' ');

  const rankPath = rankPoints
    .map(
      (p, i) =>
        `${i === 0 ? 'M' : 'L'} ${getX(p.idx).toFixed(1)} ${getRankY(p.val).toFixed(1)}`,
    )
    .join(' ');

  const activeSnap =
    hoveredIdx !== null ? snapshots[hoveredIdx] : snapshots[snapshots.length - 1];

  return (
    <div>
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <div className="flex items-center gap-4">
          {ratingPoints.length > 0 && (
            <span className="inline-flex items-center gap-1.5 font-bold text-[#047857]">
              <span
                className="h-2 w-2 rounded-full bg-[#047857]"
                aria-hidden="true"
              />
              Ort. Puan (Sol)
            </span>
          )}
          {rankPoints.length > 0 && (
            <span className="inline-flex items-center gap-1.5 font-bold text-[#1D4ED8]">
              <span
                className="h-2 w-2 rounded-full bg-[#1D4ED8]"
                aria-hidden="true"
              />
              Sıralama # (Sağ)
            </span>
          )}
        </div>
        {activeSnap && (
          <div className="rounded-[2px] border border-[#E4DFD4] bg-[#F7F5F0] px-2 py-0.5 font-mono-tabular text-[10.5px] font-semibold text-[#3A3833]">
            {formatCompactDate(activeSnap.captured_at)}
            {activeSnap.avg_rating !== null &&
              ` · ★ ${activeSnap.avg_rating.toFixed(2)}`}
            {activeSnap.chart_rank !== null && ` · #${activeSnap.chart_rank}`}
            {activeSnap.version &&
              ` · v${activeSnap.version.replace(/^v/i, '')}`}
          </div>
        )}
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Mağaza puanı ve sıralama trend grafiği"
        className="h-auto w-full overflow-visible select-none"
      >
        {[0, 0.5, 1].map((ratio) => {
          const y = padTop + ratio * plotH;
          const rLabel = (maxR - ratio * spanR).toFixed(1);
          const rankLabel = Math.round(minRank + ratio * spanRank);
          return (
            <g key={ratio}>
              <line
                x1={padLeft}
                y1={y}
                x2={width - padRight}
                y2={y}
                stroke="#E4DFD4"
                strokeDasharray="3 3"
              />
              {ratingPoints.length > 0 && (
                <text
                  x={padLeft - 6}
                  y={y + 3}
                  textAnchor="end"
                  fontSize="10"
                  fill="#047857"
                  fontWeight="600"
                >
                  {rLabel}
                </text>
              )}
              {rankPoints.length > 0 && (
                <text
                  x={width - padRight + 6}
                  y={y + 3}
                  textAnchor="start"
                  fontSize="10"
                  fill="#1D4ED8"
                  fontWeight="600"
                >
                  #{rankLabel}
                </text>
              )}
            </g>
          );
        })}

        <text
          x={padLeft}
          y={height - 6}
          textAnchor="start"
          fontSize="10"
          fill="#78736A"
        >
          {formatCompactDate(snapshots[0].captured_at)}
        </text>
        {snapshots.length > 1 && (
          <text
            x={width - padRight}
            y={height - 6}
            textAnchor="end"
            fontSize="10"
            fill="#78736A"
          >
            {formatCompactDate(snapshots[snapshots.length - 1].captured_at)}
          </text>
        )}

        {ratingPoints.length > 1 && (
          <path
            d={ratingPath}
            fill="none"
            stroke="#047857"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
        {ratingPoints.map((p) => (
          <circle
            key={`r-${p.idx}`}
            cx={getX(p.idx)}
            cy={getRatingY(p.val)}
            r={hoveredIdx === p.idx ? 4.5 : 3}
            fill="#047857"
            stroke="#FFFFFF"
            strokeWidth="1.5"
          />
        ))}

        {rankPoints.length > 1 && (
          <path
            d={rankPath}
            fill="none"
            stroke="#1D4ED8"
            strokeWidth="2.2"
            strokeDasharray="4 2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
        {rankPoints.map((p) => (
          <circle
            key={`k-${p.idx}`}
            cx={getX(p.idx)}
            cy={getRankY(p.val)}
            r={hoveredIdx === p.idx ? 4.5 : 3}
            fill="#1D4ED8"
            stroke="#FFFFFF"
            strokeWidth="1.5"
          />
        ))}

        {snapshots.map((snap, idx) => {
          const cx = getX(idx);
          const colW = snapshots.length > 1 ? plotW / snapshots.length : plotW;
          return (
            <rect
              key={snap.id}
              x={cx - colW / 2}
              y={padTop}
              width={Math.max(12, colW)}
              height={plotH}
              fill="transparent"
              onMouseEnter={() => setHoveredIdx(idx)}
              onMouseLeave={() => setHoveredIdx(null)}
            />
          );
        })}
      </svg>
    </div>
  );
}
