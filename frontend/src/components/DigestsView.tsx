import { Fragment, useEffect, useState } from 'react';
import { AlertCircle, Calendar, CheckCircle2, Sparkles } from 'lucide-react';
import { fetchDigests, peekDigestsCache } from '../lib/api';
import {
  DIGEST_SECTOR_LABELS,
  SECTOR_LABELS,
  SIGNAL_TYPE_LABELS,
  formatShortDate,
  getSectorBadgeClass,
  getSignalBadgeClass,
} from '../lib/labels';
import type { DataSource, Sector, WeeklyDigestOut } from '../types/api';

interface DigestsViewProps {
  activeSector: Sector;
  onOpenCompany: (slug: string) => void;
  onDataSource?: (source: DataSource) => void;
}

export function DigestsView({
  activeSector,
  onOpenCompany,
  onDataSource,
}: DigestsViewProps) {
  const [trackedSector, setTrackedSector] = useState<Sector>(activeSector);
  const [digests, setDigests] = useState<WeeklyDigestOut[]>(
    () => peekDigestsCache({ sector: activeSector, limit: 12 })?.data.items ?? [],
  );
  const [loading, setLoading] = useState(
    () => !peekDigestsCache({ sector: activeSector, limit: 12 }),
  );
  const [error, setError] = useState<string | null>(null);

  if (activeSector !== trackedSector) {
    setTrackedSector(activeSector);
    const nextCache = peekDigestsCache({ sector: activeSector, limit: 12 });
    if (nextCache) {
      setDigests(nextCache.data.items);
      setLoading(false);
      setError(null);
    } else {
      setDigests([]);
      setLoading(true);
      setError(null);
    }
  }

  useEffect(() => {
    const cached = peekDigestsCache({ sector: activeSector, limit: 12 });
    if (cached) {
      setDigests(cached.data.items);
      onDataSource?.(cached.data.data_source);
      setLoading(false);
      setError(null);
      if (cached.isFresh) {
        return;
      }
    } else {
      setDigests([]);
      setLoading(true);
      setError(null);
    }

    const controller = new AbortController();

    fetchDigests({ sector: activeSector, limit: 12 }, controller.signal)
      .then((res) => {
        setDigests(res.items);
        onDataSource?.(res.data_source);
        setError(null);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        if (!cached) {
          setError(
            err instanceof Error
              ? err.message
              : 'Haftalık özetler yüklenemedi.',
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [activeSector, onDataSource]);

  const sectorSubtitle =
    activeSector === 'fintech'
      ? 'TR ve Global Fintech ile BDDK/TCMB dikeyindeki haftalık kritik ürün hareketleri ve PM çıkarımları'
      : activeSector === 'gaming'
        ? 'Mobil Oyun dikeyindeki haftalık LiveOps, monetizasyon ve mağaza trend özetleri'
        : 'Mobil Uygulama dikeyindeki haftalık AI, abonelik, paywall ve mağaza trend özetleri';
  const sectorDotBg =
    activeSector === 'fintech'
      ? 'bg-[#22C55E]'
      : activeSector === 'gaming'
        ? 'bg-[#A78BFA]'
        : 'bg-[#38BDF8]';

  return (
    <div className="space-y-5">
      {/* Section Header */}
      <div className="dot-grid-card flex flex-col gap-3 rounded-xl border border-[#242428] p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-bold text-[#FAFAFA]">
            {SECTOR_LABELS[activeSector]} — Haftalık Yönetici Özetleri
          </h2>
          <p className="mt-1 text-xs text-[#71717A]">{sectorSubtitle}</p>
        </div>

        <span
          className={`inline-flex w-fit items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${getSectorBadgeClass(activeSector)}`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${sectorDotBg}`}
            aria-hidden="true"
          />
          {DIGEST_SECTOR_LABELS[activeSector]}
        </span>
      </div>

      {loading && (
        <div className="space-y-4">
          {[0, 1].map((i) => (
            <div
              key={i}
              className="h-64 animate-pulse rounded-xl border border-[#242428] bg-[#161618] p-5"
            />
          ))}
        </div>
      )}

      {error && !loading && (
        <div className="callout-rose flex items-start gap-3 rounded-xl border p-4 text-sm text-[#FAFAFA]">
          <AlertCircle
            className="mt-0.5 h-5 w-5 shrink-0 text-[#FB7185]"
            aria-hidden="true"
          />
          <div>
            <p className="font-semibold">Özetler yüklenemedi</p>
            <p className="mt-0.5 text-xs text-[#B4B4BC]">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && digests.length === 0 && (
        <div className="rounded-xl border border-[#242428] bg-[#161618] p-10 text-center">
          <p className="text-sm font-medium text-[#B4B4BC]">
            {SECTOR_LABELS[activeSector]} sektörü için henüz haftalık özet oluşturulmamış.
          </p>
        </div>
      )}

      {!loading && !error && digests.length > 0 && (
        <div className="space-y-5">
          {digests.map((digest) => (
            <article
              key={digest.id}
              className="rounded-xl border border-[#242428] bg-[#161618] p-5 sm:p-6"
            >
              {/* Meta bar */}
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-md border border-[#242428] bg-[#111114] px-2.5 py-1 text-xs font-medium text-[#B4B4BC] tabular-nums">
                    <Calendar
                      className="h-3.5 w-3.5 text-[#71717A]"
                      aria-hidden="true"
                    />
                    {formatShortDate(digest.week_start)} –{' '}
                    {formatShortDate(digest.week_end)}
                  </span>

                  <span
                    className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                      digest.sector === 'fintech'
                        ? 'pill-emerald'
                        : digest.sector === 'gaming'
                          ? 'pill-violet'
                          : digest.sector === 'mobile_apps'
                            ? 'pill-sky'
                            : 'pill-neutral'
                    }`}
                  >
                    {DIGEST_SECTOR_LABELS[digest.sector]}
                  </span>
                </div>

                {digest.webhook_sent_at && (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-[#4ADE80]">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Bildirim gönderildi</span>
                  </span>
                )}
              </div>

              {/* Title */}
              <h3 className="mt-3 text-lg font-bold text-[#FAFAFA] sm:text-xl">
                {digest.title}
              </h3>

              {/* Highlights Grid */}
              {digest.highlights.length > 0 && (
                <div className="mt-4">
                  <h4 className="mb-2.5 flex items-center gap-1.5 text-[11px] font-bold tracking-[0.08em] text-[#71717A] uppercase">
                    <Sparkles
                      className="h-3.5 w-3.5 text-[#FBBF24]"
                      aria-hidden="true"
                    />
                    <span>Haftanın Öne Çıkan Sinyalleri</span>
                  </h4>
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
                    {digest.highlights.map((hl, idx) => (
                      <div
                        key={`${digest.id}-hl-${idx}`}
                        className="flex flex-col justify-between rounded-xl border border-[#242428] bg-[#111114] p-3.5"
                      >
                        <div>
                          <div className="flex flex-wrap items-center justify-between gap-1.5">
                            {hl.company_slug &&
                            hl.company_slug !== 'regulatory' &&
                            hl.company_slug !== 'sector_radar' ? (
                              <button
                                type="button"
                                onClick={() => onOpenCompany(hl.company_slug!)}
                                className="text-xs font-bold text-[#FAFAFA] hover:text-[#4ADE80] hover:underline"
                              >
                                {hl.company_name}
                              </button>
                            ) : (
                              <span className="text-xs font-bold text-[#FBBF24]">
                                {hl.company_name}
                              </span>
                            )}
                            <span className="rounded border border-[#2A2A30] bg-[#18181C] px-1.5 py-0.5 font-mono text-[10.5px] font-bold text-[#FAFAFA] tabular-nums">
                              Etki {hl.impact_score}/5
                            </span>
                          </div>

                          <div className="mt-2">
                            <span
                              className={`inline-flex rounded-full border px-2 py-0.5 text-[10.5px] font-semibold ${getSignalBadgeClass(hl.signal_type)}`}
                            >
                              {SIGNAL_TYPE_LABELS[hl.signal_type]}
                            </span>
                          </div>

                          <p className="mt-2 text-sm leading-snug font-semibold text-[#FAFAFA]">
                            {hl.headline}
                          </p>
                        </div>

                        <p className="mt-2.5 border-t border-[#242428] pt-2 text-xs leading-relaxed text-[#B4B4BC]">
                          {hl.takeaway}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Summary Markdown Body */}
              {digest.summary_markdown && (
                <div className="mt-5 border-t border-[#242428] pt-4">
                  <MarkdownSummary content={digest.summary_markdown} />
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

function renderInlineBold(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-[#FAFAFA]">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

function MarkdownSummary({ content }: { content: string }) {
  const lines = content.split('\n');
  const blocks: Array<
    | { type: 'heading'; text: string }
    | { type: 'list'; items: string[] }
    | { type: 'paragraph'; text: string }
  > = [];

  let currentList: string[] = [];

  const flushList = () => {
    if (currentList.length > 0) {
      blocks.push({ type: 'list', items: currentList });
      currentList = [];
    }
  };

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      flushList();
      continue;
    }

    if (line.startsWith('#')) {
      flushList();
      blocks.push({ type: 'heading', text: line.replace(/^#+\s*/, '') });
    } else if (/^[-*]\s+/.test(line)) {
      currentList.push(line.replace(/^[-*]\s+/, ''));
    } else {
      flushList();
      blocks.push({ type: 'paragraph', text: line });
    }
  }
  flushList();

  return (
    <div className="space-y-2.5 text-[14px] leading-relaxed text-[#B4B4BC]">
      {blocks.map((block, idx) => {
        if (block.type === 'heading') {
          return (
            <h4 key={idx} className="pt-1 text-sm font-bold text-[#FAFAFA]">
              {renderInlineBold(block.text)}
            </h4>
          );
        }
        if (block.type === 'list') {
          return (
            <ul key={idx} className="space-y-1.5 pl-1">
              {block.items.map((item, itemIdx) => (
                <li key={itemIdx} className="flex items-start gap-2">
                  <span
                    className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#52525B]"
                    aria-hidden="true"
                  />
                  <span>{renderInlineBold(item)}</span>
                </li>
              ))}
            </ul>
          );
        }
        return <p key={idx}>{renderInlineBold(block.text)}</p>;
      })}
    </div>
  );
}
