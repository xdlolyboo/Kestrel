import { Fragment, useEffect, useState } from 'react';
import { AlertCircle, Calendar, CheckCircle2, FileText } from 'lucide-react';
import { fetchDigests, peekDigestsCache } from '../lib/api';
import {
  DIGEST_SECTOR_LABELS,
  SECTOR_FILTER_LABELS,
  SIGNAL_TYPE_LABELS,
  formatShortDate,
  getSectorBadgeClass,
  getSignalBadgeClass,
  type SectorFilter,
} from '../lib/labels';
import type { DataSource, WeeklyDigestOut } from '../types/api';

interface DigestsViewProps {
  activeSector: SectorFilter;
  onOpenCompany: (slug: string) => void;
  onDataSource?: (source: DataSource) => void;
}

export function DigestsView({
  activeSector,
  onOpenCompany,
  onDataSource,
}: DigestsViewProps) {
  const apiSector = activeSector === 'all' ? undefined : activeSector;
  const [trackedSector, setTrackedSector] = useState<SectorFilter>(activeSector);
  const [digests, setDigests] = useState<WeeklyDigestOut[]>(
    () => peekDigestsCache({ sector: apiSector, limit: 12 })?.data.items ?? [],
  );
  const [loading, setLoading] = useState(
    () => !peekDigestsCache({ sector: apiSector, limit: 12 }),
  );
  const [error, setError] = useState<string | null>(null);

  if (activeSector !== trackedSector) {
    setTrackedSector(activeSector);
    const nextCache = peekDigestsCache({ sector: apiSector, limit: 12 });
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
    const cached = peekDigestsCache({ sector: apiSector, limit: 12 });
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

    fetchDigests({ sector: apiSector, limit: 12 }, controller.signal)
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
  }, [apiSector, onDataSource]);

  const sectorSubtitle =
    activeSector === 'all'
      ? 'Fintech, Mobil Oyun ve Mobil Uygulama dikeylerindeki tüm haftalık yönetici bültenleri'
      : activeSector === 'fintech'
        ? 'TR ve Global Fintech ile BDDK/TCMB dikeyindeki haftalık kritik ürün hareketleri ve PM çıkarımları'
        : activeSector === 'gaming'
          ? 'Mobil Oyun dikeyindeki haftalık LiveOps, monetizasyon ve mağaza trend özetleri'
          : 'Mobil Uygulama dikeyindeki haftalık AI, abonelik, paywall ve mağaza trend özetleri';

  return (
    <div className="space-y-6">
      {/* Editorial Section Masthead */}
      <header className="flex flex-col gap-3 border-b-2 border-[#141413] pb-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="section-rule-heading editorial-kicker text-[#B91C1C]">
            Haftalık Brifing Arşivi
          </p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-[-0.025em] text-[#141413] sm:text-[28px]">
            {SECTOR_FILTER_LABELS[activeSector]} — Haftalık Yönetici Özetleri
          </h1>
          <p className="mt-1 text-sm text-[#5C5851]">{sectorSubtitle}</p>
        </div>

        <span
          className={`inline-flex w-fit items-center gap-1.5 rounded-[2px] border px-2.5 py-1 text-[11px] font-bold tracking-[0.06em] uppercase ${
            activeSector === 'all'
              ? 'tag-stone'
              : getSectorBadgeClass(activeSector)
          }`}
        >
          <FileText className="h-3.5 w-3.5" aria-hidden="true" />
          {DIGEST_SECTOR_LABELS[activeSector]}
        </span>
      </header>

      {loading && (
        <div className="space-y-5">
          {[0, 1].map((i) => (
            <div
              key={i}
              className="h-64 animate-pulse rounded-[4px] border border-[#E4DFD4] bg-white p-6"
            />
          ))}
        </div>
      )}

      {error && !loading && (
        <div className="takeaway-note-crimson flex items-start gap-3 rounded-[4px] p-4 text-sm text-[#141413]">
          <AlertCircle
            className="mt-0.5 h-5 w-5 shrink-0 text-[#B91C1C]"
            aria-hidden="true"
          />
          <div>
            <p className="font-bold">Özetler yüklenemedi</p>
            <p className="mt-0.5 text-xs text-[#5C5851]">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && digests.length === 0 && (
        <div className="rounded-[4px] border border-[#E4DFD4] bg-white p-10 text-center">
          <p className="text-sm font-medium text-[#5C5851]">
            {SECTOR_FILTER_LABELS[activeSector]} için henüz haftalık özet oluşturulmamış.
          </p>
        </div>
      )}

      {!loading && !error && digests.length > 0 && (
        <div className="space-y-7">
          {digests.map((digest) => (
            <article
              key={digest.id}
              className="rounded-[4px] border border-[#DFD9CC] bg-white p-6 sm:p-8"
            >
              {/* Briefing Issue Header */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E4DFD4] pb-3.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-[2px] border border-[#DDD7CA] bg-[#F7F5F0] px-2.5 py-1 font-mono-tabular text-xs font-semibold text-[#3A3833]">
                    <Calendar
                      className="h-3.5 w-3.5 text-[#78736A]"
                      aria-hidden="true"
                    />
                    {formatShortDate(digest.week_start)} –{' '}
                    {formatShortDate(digest.week_end)}
                  </span>

                  <span
                    className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 text-[10.5px] font-bold tracking-[0.05em] uppercase ${
                      digest.sector === 'all'
                        ? 'tag-stone'
                        : getSectorBadgeClass(digest.sector)
                    }`}
                  >
                    {DIGEST_SECTOR_LABELS[digest.sector]}
                  </span>
                </div>

                {digest.webhook_sent_at && (
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#065F46]">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Bildirim gönderildi</span>
                  </span>
                )}
              </div>

              {/* Briefing Title */}
              <h2 className="mt-4 font-display text-xl leading-snug font-extrabold tracking-[-0.02em] text-[#141413] sm:text-2xl">
                {digest.title}
              </h2>

              {/* Highlights Grid */}
              {digest.highlights.length > 0 && (
                <div className="mt-5">
                  <h3 className="section-rule-heading editorial-kicker mb-3 text-[#5C5851]">
                    Haftanın Öne Çıkan Sinyalleri
                  </h3>
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {digest.highlights.map((hl, idx) => (
                      <div
                        key={`${digest.id}-hl-${idx}`}
                        className="flex flex-col justify-between rounded-[3px] border border-[#E4DFD4] bg-[#FAF8F4] p-4"
                      >
                        <div>
                          <div className="flex flex-wrap items-center justify-between gap-1.5">
                            {hl.company_slug &&
                            hl.company_slug !== 'regulatory' &&
                            hl.company_slug !== 'sector_radar' ? (
                              <button
                                type="button"
                                onClick={() => onOpenCompany(hl.company_slug!)}
                                className="text-xs font-extrabold tracking-[0.03em] text-[#141413] uppercase hover:text-[#B91C1C] hover:underline"
                              >
                                {hl.company_name}
                              </button>
                            ) : (
                              <span className="text-xs font-extrabold tracking-[0.03em] text-[#991B1B] uppercase">
                                {hl.company_name}
                              </span>
                            )}
                            <span className="font-mono-tabular text-[11px] font-bold text-[#B91C1C]">
                              ETKİ {hl.impact_score}/5
                            </span>
                          </div>

                          <div className="mt-2">
                            <span
                              className={`inline-flex rounded-[2px] border px-1.5 py-0.5 text-[10px] font-bold uppercase ${getSignalBadgeClass(hl.signal_type)}`}
                            >
                              {SIGNAL_TYPE_LABELS[hl.signal_type]}
                            </span>
                          </div>

                          <p className="mt-2.5 font-display text-[14.5px] leading-snug font-bold text-[#141413]">
                            {hl.headline}
                          </p>
                        </div>

                        <p className="mt-3 border-t border-[#E4DFD4] pt-2.5 text-xs leading-relaxed text-[#5C5851]">
                          {hl.takeaway}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Editorial Summary Markdown Body */}
              {digest.summary_markdown && (
                <div className="mt-6 border-t border-[#E4DFD4] pt-5">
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
        <strong key={idx} className="font-bold text-[#141413]">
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
    <div className="max-w-3xl space-y-3 text-[15px] leading-[1.7] text-[#3A3833]">
      {blocks.map((block, idx) => {
        if (block.type === 'heading') {
          return (
            <h4
              key={idx}
              className="pt-2 font-display text-base font-bold text-[#141413]"
            >
              {renderInlineBold(block.text)}
            </h4>
          );
        }
        if (block.type === 'list') {
          return (
            <ul key={idx} className="space-y-1.5 pl-1">
              {block.items.map((item, itemIdx) => (
                <li key={itemIdx} className="flex items-start gap-2.5">
                  <span
                    className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#B91C1C]"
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
