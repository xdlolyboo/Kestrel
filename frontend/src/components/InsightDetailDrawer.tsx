import { memo, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ExternalLink,
  Globe,
  Lightbulb,
  MessageSquare,
  Radar,
  Scale,
  Star,
  Target,
  ThumbsDown,
  ThumbsUp,
  X,
} from 'lucide-react';
import { fetchInsightDetail, peekInsightDetailCache } from '../lib/api';
import {
  ITEM_TYPE_LABELS,
  REGION_LABELS,
  SENTIMENT_LABELS,
  SIGNAL_TYPE_LABELS,
  TARGET_METRIC_LABELS,
  extractHostname,
  formatDateTime,
  formatModelLabel,
  getSectorBadgeClass,
  getSentimentBadgeClass,
  getSignalBadgeClass,
  getSignalColorHex,
} from '../lib/labels';
import type {
  InsightDetailResponse,
  InsightOut,
  RawEvidenceOut,
} from '../types/api';

interface InsightDetailDrawerProps {
  insight: InsightOut | null;
  onClose: () => void;
  onOpenCompany: (slug: string) => void;
}

export const InsightDetailDrawer = memo(function InsightDetailDrawer({
  insight,
  onClose,
  onOpenCompany,
}: InsightDetailDrawerProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [detail, setDetail] = useState<InsightDetailResponse | null>(() =>
    insight ? (peekInsightDetailCache(insight.id)?.data ?? null) : null,
  );
  const [loading, setLoading] = useState(false);

  // Manage top-layer modal open/close state
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (insight) {
      if (!dialog.open) {
        dialog.showModal();
      }
    } else if (dialog.open) {
      dialog.close();
    }
  }, [insight]);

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

  // Fetch full untruncated raw source content whenever insight opens
  useEffect(() => {
    if (!insight) {
      setDetail(null);
      setLoading(false);
      return;
    }

    const cached = peekInsightDetailCache(insight.id);
    if (cached) {
      setDetail(cached.data);
      if (cached.isFresh) {
        setLoading(false);
        return;
      }
    } else {
      setDetail(null);
    }

    const controller = new AbortController();
    setLoading(true);

    fetchInsightDetail(insight.id, controller.signal)
      .then((res) => {
        setDetail(res);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [insight]);

  const activeInsight = detail?.insight ?? insight;

  const fallbackEvidence = useMemo<RawEvidenceOut[]>(() => {
    if (!activeInsight) return [];
    return activeInsight.evidence_snippets.map((snippet) => ({
      id: snippet.item_id,
      item_type: snippet.item_type,
      source_name: snippet.source_name,
      title: snippet.title,
      content: snippet.excerpt,
      url: snippet.url,
      published_at: snippet.published_at,
      rating: snippet.rating,
      metadata: {},
    }));
  }, [activeInsight]);

  const sources = detail?.raw_items.length ? detail.raw_items : fallbackEvidence;

  const primarySource = useMemo(() => {
    for (const item of sources) {
      const host = extractHostname(item.url);
      if (host) {
        return { url: item.url, hostname: host, sourceName: item.source_name };
      }
    }
    if (!activeInsight) return null;
    const q = encodeURIComponent(
      activeInsight.company_slug
        ? `${activeInsight.company_name} ${activeInsight.title}`
        : activeInsight.title,
    );
    return {
      url: `https://news.google.com/search?q=${q}`,
      hostname: 'news.google.com',
      sourceName: 'Google News',
    };
  }, [sources, activeInsight]);

  if (!activeInsight) {
    return (
      <dialog
        ref={dialogRef}
        className="pm-modal"
        aria-labelledby="insight-detail-title"
        onClose={onClose}
        {...({ closedby: 'any' } as Record<string, string>)}
      />
    );
  }

  const {
    company_slug,
    company_name,
    sector,
    region,
    title,
    signal_type,
    feature_summary,
    target_metric,
    sentiment_breakdown,
    pm_takeaway,
    impact_score,
    correlated_version,
    rating_delta,
    model_used,
    created_at,
  } = activeInsight;

  const isRegulatory = signal_type === 'regulatory' || sector === null;
  const hasAnomaly = correlated_version !== null || rating_delta !== null;
  const clampedImpact = Math.max(1, Math.min(5, Math.round(impact_score)));
  const signalDotColor = getSignalColorHex(signal_type);
  const rawScore = sentiment_breakdown.sentiment_score;
  const normalizedScore =
    rawScore < 0 ? (rawScore + 1) / 2 : rawScore <= 1 ? rawScore : rawScore / 100;
  const sentimentPct = Math.max(0, Math.min(100, Math.round(normalizedScore * 100)));

  const takeawayClass = isRegulatory
    ? 'callout-amber'
    : sector === 'gaming'
      ? 'callout-violet'
      : sector === 'mobile_apps'
        ? 'callout-sky'
        : 'callout-emerald';

  const takeawayIconColor = isRegulatory
    ? 'text-[#FBBF24]'
    : sector === 'gaming'
      ? 'text-[#A78BFA]'
      : sector === 'mobile_apps'
        ? 'text-[#38BDF8]'
        : 'text-[#4ADE80]';

  const sentimentBarColor =
    sentiment_breakdown.dominant_sentiment === 'positive'
      ? 'bg-[#22C55E]'
      : sentiment_breakdown.dominant_sentiment === 'negative'
        ? 'bg-[#F43F5E]'
        : 'bg-[#F59E0B]';

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="insight-detail-title"
      onClose={onClose}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="pm-modal"
      {...({ closedby: 'any' } as Record<string, string>)}
    >
      <div className="flex h-full flex-col bg-[#141416] text-[#FAFAFA]">
        {/* Sticky Top Header */}
        <div className="border-b border-[#242428] bg-[#161618] px-6 py-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 flex-wrap items-center gap-2">
              {company_slug ? (
                <button
                  type="button"
                  onClick={() => onOpenCompany(company_slug)}
                  title={`${company_name} mağaza grafiklerini aç`}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[#2A2A30] bg-[#1C1C20] px-2.5 py-1 text-xs font-bold text-[#FAFAFA] transition-colors hover:border-[#3A3A44] hover:bg-[#222228]"
                >
                  <span>{company_name}</span>
                  <span className="text-[10px] text-[#71717A]" aria-hidden="true">
                    ↗
                  </span>
                </button>
              ) : isRegulatory ? (
                <span className="pill-amber inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-bold">
                  <Scale className="h-3 w-3" aria-hidden="true" />
                  <span>{company_name}</span>
                </span>
              ) : (
                <span
                  className={`${getSectorBadgeClass(sector)} inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-bold`}
                >
                  <Radar className="h-3 w-3" aria-hidden="true" />
                  <span>{company_name}</span>
                </span>
              )}

              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getSignalBadgeClass(signal_type)}`}
              >
                <span
                  className="h-1.5 w-1.5 rounded-full"
                  style={{
                    backgroundColor: signalDotColor,
                    boxShadow: `0 0 6px ${signalDotColor}`,
                  }}
                  aria-hidden="true"
                />
                <span>{SIGNAL_TYPE_LABELS[signal_type]}</span>
              </span>

              {region && (
                <span className="pill-neutral inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-semibold">
                  {REGION_LABELS[region]}
                </span>
              )}

              <span className="rounded-md border border-[#2A2A30] bg-[#111114] px-2 py-0.5 font-mono text-[11px] font-bold text-[#FAFAFA] tabular-nums">
                Etki {clampedImpact}/5
              </span>
            </div>

            <button
              type="button"
              onClick={onClose}
              aria-label="Haber detayını kapat"
              className="shrink-0 rounded-lg border border-[#242428] bg-[#111114] p-1.5 text-[#71717A] transition-colors hover:border-[#32323A] hover:text-[#FAFAFA]"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs">
            <time dateTime={created_at} className="text-[#71717A] tabular-nums">
              {formatDateTime(created_at)} · AI Sentezi ({formatModelLabel(model_used)})
            </time>

            {primarySource && (
              <a
                href={primarySource.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#22C55E]/35 bg-[#22C55E]/12 px-3 py-1 text-xs font-semibold text-[#4ADE80] transition-colors hover:border-[#22C55E]/60 hover:bg-[#22C55E]/20"
              >
                <Globe className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span>Asıl Kaynağa Git ({primarySource.hostname})</span>
                <ExternalLink className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              </a>
            )}
          </div>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 space-y-5 overflow-y-auto px-6 py-5">
          {/* Title & Metadata Pills */}
          <div>
            <h2
              id="insight-detail-title"
              className="text-xl leading-snug font-bold text-[#FAFAFA]"
            >
              {title}
            </h2>

            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#2A2A30] bg-[#111114] px-3 py-1 text-[11px] font-semibold text-[#B4B4BC]">
                <Target className="h-3 w-3 text-[#71717A]" aria-hidden="true" />
                <span>{TARGET_METRIC_LABELS[target_metric] ?? target_metric}</span>
              </span>

              {hasAnomaly && (
                <span className="pill-rose inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-semibold tabular-nums">
                  <AlertTriangle className="h-3 w-3 shrink-0" aria-hidden="true" />
                  {correlated_version && <span>{correlated_version}</span>}
                  {correlated_version && rating_delta !== null && (
                    <span aria-hidden="true">·</span>
                  )}
                  {rating_delta !== null && (
                    <span>
                      {rating_delta > 0
                        ? `+${rating_delta.toFixed(2)}`
                        : rating_delta.toFixed(2)}
                      ★
                    </span>
                  )}
                </span>
              )}
            </div>
          </div>

          {/* Summary */}
          <section className="rounded-xl border border-[#242428] bg-[#161618] p-4">
            <h3 className="text-[11px] font-bold tracking-[0.08em] text-[#71717A] uppercase">
              Ne Değişti?
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-[#E4E4E7]">
              {feature_summary}
            </p>
          </section>

          {/* PM Takeaway Callout */}
          <section className={`rounded-xl border p-4 ${takeawayClass}`}>
            <div className="flex items-center gap-1.5">
              <Lightbulb
                className={`h-4 w-4 shrink-0 ${takeawayIconColor}`}
                aria-hidden="true"
              />
              <h3 className="text-[11px] font-bold tracking-[0.08em] text-[#FAFAFA] uppercase">
                PM Takeaway &amp; Aksiyon Önerisi
              </h3>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-[#FAFAFA]">
              {pm_takeaway}
            </p>
          </section>

          {/* Sentiment Breakdown */}
          <section className="rounded-xl border border-[#242428] bg-[#161618] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-[11px] font-bold tracking-[0.08em] text-[#71717A] uppercase">
                Kullanıcı Tepkisi &amp; Duygu Analizi
              </h3>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-medium text-[#71717A] tabular-nums">
                  %{sentimentPct}
                </span>
                <span
                  className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold ${getSentimentBadgeClass(
                    sentiment_breakdown.dominant_sentiment,
                  )}`}
                >
                  {SENTIMENT_LABELS[sentiment_breakdown.dominant_sentiment]}
                </span>
              </div>
            </div>

            <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-[#1C1C20]">
              <div
                className={`h-full rounded-full ${sentimentBarColor}`}
                style={{ width: `${sentimentPct}%` }}
              />
            </div>

            <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-[#FB7185]">
                  <ThumbsDown className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Öne Çıkan Şikayetler</span>
                </div>
                {sentiment_breakdown.top_complaints.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[#B4B4BC]">
                    {sentiment_breakdown.top_complaints.map((item, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span
                          className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-[#FB7185]"
                          aria-hidden="true"
                        />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1.5 text-xs text-[#71717A]">
                    Belirgin şikayet tespit edilmedi.
                  </p>
                )}
              </div>

              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-[#4ADE80]">
                  <ThumbsUp className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Öne Çıkan Övgüler</span>
                </div>
                {sentiment_breakdown.top_praises.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[#B4B4BC]">
                    {sentiment_breakdown.top_praises.map((item, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span
                          className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-[#4ADE80]"
                          aria-hidden="true"
                        />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1.5 text-xs text-[#71717A]">
                    Belirgin övgü tespit edilmedi.
                  </p>
                )}
              </div>
            </div>
          </section>

          {/* Untruncated Original Source Items */}
          <section className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-[11px] font-bold tracking-[0.08em] text-[#71717A] uppercase">
                Kaynak Haberler &amp; Orijinal Metinler ({sources.length})
              </h3>
              {loading && (
                <span className="font-mono text-[11px] text-[#71717A]">
                  Tam metin yükleniyor...
                </span>
              )}
            </div>

            {sources.map((src, idx) => {
              const host = extractHostname(src.url);
              const hnUrl =
                typeof src.metadata?.hn_url === 'string' &&
                extractHostname(src.metadata.hn_url)
                  ? src.metadata.hn_url
                  : null;
              return (
                <article
                  key={`${src.id}-${idx}`}
                  className="isolated-panel rounded-xl border border-[#242428] bg-[#161618] p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded border border-[#2A2A30] bg-[#111114] px-2 py-0.5 text-xs font-semibold text-[#FAFAFA]">
                        {src.source_name}
                      </span>
                      <span className="pill-neutral rounded border px-2 py-0.5 text-[10.5px] font-medium">
                        {ITEM_TYPE_LABELS[src.item_type] ?? src.item_type}
                      </span>
                      {src.rating !== null && (
                        <span className="inline-flex items-center gap-0.5 text-xs font-semibold text-[#FBBF24] tabular-nums">
                          <Star
                            className="h-3 w-3 fill-[#FBBF24] text-[#FBBF24]"
                            aria-hidden="true"
                          />
                          {src.rating}/5
                        </span>
                      )}
                    </div>
                    <time
                      dateTime={src.published_at}
                      className="text-xs text-[#71717A] tabular-nums"
                    >
                      {formatDateTime(src.published_at)}
                    </time>
                  </div>

                  {src.title && (
                    <h4 className="mt-2.5 text-sm font-semibold text-[#FAFAFA]">
                      {src.title}
                    </h4>
                  )}

                  {src.content && (
                    <p className="mt-2 whitespace-pre-line text-xs leading-relaxed text-[#C4C4CC]">
                      {src.content}
                    </p>
                  )}

                  {(host || hnUrl) && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-[#202024] pt-2.5">
                      {host && (
                        <a
                          href={src.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-lg border border-[#242428] bg-[#111114] px-3 py-1.5 text-xs font-semibold text-[#4ADE80] transition-colors hover:border-[#22C55E]/40 hover:bg-[#1B1F1D]"
                        >
                          <Globe className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                          <span>{host} — Asıl Kaynağa Git</span>
                          <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                        </a>
                      )}
                      {hnUrl && (
                        <a
                          href={hnUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-lg border border-[#242428] bg-[#111114] px-3 py-1.5 text-xs font-semibold text-[#FBBF24] transition-colors hover:border-[#F59E0B]/40"
                        >
                          <MessageSquare
                            className="h-3.5 w-3.5 shrink-0"
                            aria-hidden="true"
                          />
                          <span>Hacker News Tartışması</span>
                          <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                        </a>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </section>
        </div>
      </div>
    </dialog>
  );
});
