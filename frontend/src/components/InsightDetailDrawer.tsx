import { memo, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Clock,
  ExternalLink,
  Globe,
  Lightbulb,
  MessageSquare,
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
  SECTOR_LABELS,
  SENTIMENT_LABELS,
  SIGNAL_TYPE_LABELS,
  TARGET_METRIC_LABELS,
  estimateReadingMinutes,
  extractHostname,
  formatDateTime,
  formatModelLabel,
  getImpactLabel,
  getSentimentBadgeClass,
  getSignalBadgeClass,
  normalizeSentimentPercent,
} from '../lib/labels';
import type {
  InsightDetailResponse,
  InsightOut,
  RawEvidenceOut,
} from '../types/api';
import { EditorialCover } from './EditorialCover';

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
  const sentimentPct = normalizeSentimentPercent(
    sentiment_breakdown.sentiment_score,
  );
  const readMinutes = estimateReadingMinutes(activeInsight);

  const sentimentBarColor =
    sentiment_breakdown.dominant_sentiment === 'positive'
      ? 'bg-[#047857]'
      : sentiment_breakdown.dominant_sentiment === 'negative'
        ? 'bg-[#B91C1C]'
        : 'bg-[#B45309]';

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
      <div className="flex h-full flex-col bg-white text-[#141413]">
        {/* Sticky Editorial Reader Header */}
        <div className="shrink-0 border-b border-[#E4DFD4] bg-[#FAF8F4] px-5 py-3.5 sm:px-7">
          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 flex-wrap items-center gap-2">
              {company_slug ? (
                <button
                  type="button"
                  onClick={() => onOpenCompany(company_slug)}
                  title={`${company_name} şirket profilini aç`}
                  className="inline-flex items-center gap-1 rounded-[2px] border border-[#141413] bg-[#141413] px-2.5 py-0.5 text-[11px] font-bold tracking-[0.04em] text-[#FAF8F4] uppercase transition-colors hover:bg-[#B91C1C] hover:border-[#B91C1C]"
                >
                  <span>{company_name}</span>
                  <span aria-hidden="true">↗</span>
                </button>
              ) : (
                <span className="tag-crimson inline-flex items-center gap-1 rounded-[2px] border px-2 py-0.5 text-[11px] font-bold uppercase">
                  {isRegulatory && <Scale className="h-3 w-3" aria-hidden="true" />}
                  <span>{company_name}</span>
                </span>
              )}

              <span
                className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 text-[10.5px] font-bold tracking-[0.04em] uppercase ${getSignalBadgeClass(signal_type)}`}
              >
                {SIGNAL_TYPE_LABELS[signal_type]}
              </span>

              {sector && (
                <span className="hidden text-xs font-medium text-[#5C5851] sm:inline">
                  {SECTOR_LABELS[sector]}
                </span>
              )}

              {region && (
                <span className="rounded-[2px] border border-[#DDD7CA] bg-white px-1.5 py-0.5 font-mono-tabular text-[10.5px] font-semibold text-[#5C5851]">
                  {REGION_LABELS[region]}
                </span>
              )}
            </div>

            <div className="flex shrink-0 items-center gap-2">
              {primarySource && (
                <a
                  href={primarySource.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="hidden items-center gap-1.5 rounded-[3px] bg-[#B91C1C] px-3 py-1.5 text-[11.5px] font-bold text-[#FAF8F4] transition-colors hover:bg-[#991B1B] sm:inline-flex"
                >
                  <Globe className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span>Asıl Kaynağa Git</span>
                  <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                </a>
              )}

              <button
                type="button"
                onClick={onClose}
                aria-label="Raporu kapat"
                className="rounded-sm border border-[#D8D2C5] bg-white p-1.5 text-[#5C5851] transition-colors hover:border-[#141413] hover:text-[#141413]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>

        {/* Scrollable Article Content */}
        <div className="flex-1 overflow-y-auto">
          {/* Generative Editorial Article Banner */}
          <div className="border-b border-[#E4DFD4]">
            <EditorialCover insight={activeInsight} variant="banner" />
          </div>

          <div className="mx-auto max-w-4xl space-y-6 px-5 py-6 sm:px-8 sm:py-7">
            {/* Headline & Byline */}
            <header className="border-b border-[#E4DFD4] pb-5">
              <div className="flex flex-wrap items-center gap-2 text-[11px] font-bold tracking-[0.07em] uppercase">
                <span className="text-[#B91C1C]">
                  ETKİ {clampedImpact}/5 · {getImpactLabel(clampedImpact)}
                </span>
                <span className="text-[#CFC8BA]" aria-hidden="true">
                  |
                </span>
                <span className="inline-flex items-center gap-1 text-[#5C5851]">
                  <Target className="h-3 w-3" aria-hidden="true" />
                  {TARGET_METRIC_LABELS[target_metric] ?? target_metric}
                </span>
                {hasAnomaly && (
                  <>
                    <span className="text-[#CFC8BA]" aria-hidden="true">
                      |
                    </span>
                    <span className="tag-crimson inline-flex items-center gap-1 rounded-[2px] border px-1.5 py-0.5 font-mono-tabular">
                      <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                      {correlated_version && (
                        <span>v{correlated_version.replace(/^v/i, '')}</span>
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
                  </>
                )}
              </div>

              <h2
                id="insight-detail-title"
                className="mt-3 font-display text-2xl leading-[1.16] font-extrabold tracking-[-0.025em] text-[#141413] sm:text-[30px]"
              >
                {title}
              </h2>

              <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 text-xs text-[#6E6A63]">
                <div className="flex flex-wrap items-center gap-2 font-mono-tabular">
                  <time dateTime={created_at}>{formatDateTime(created_at)}</time>
                  <span aria-hidden="true">·</span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3 w-3" aria-hidden="true" />
                    {readMinutes} dk okuma
                  </span>
                  <span aria-hidden="true">·</span>
                  <span>Sentez: {formatModelLabel(model_used)}</span>
                </div>

                {primarySource && (
                  <a
                    href={primarySource.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-semibold text-[#B91C1C] hover:underline sm:hidden"
                  >
                    <span>Asıl Kaynak ({primarySource.hostname})</span>
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                )}
              </div>
            </header>

            {/* Lead Summary Prose */}
            <section>
              <h3 className="section-rule-heading editorial-kicker text-[#5C5851]">
                Ne Değişti?
              </h3>
              <p className="mt-2.5 text-[15.5px] leading-[1.7] text-[#242320]">
                {feature_summary}
              </p>
            </section>

            {/* Editorial PM Takeaway Callout */}
            <section className="takeaway-note rounded-[4px] p-4 sm:p-5">
              <div className="flex items-center gap-1.5 text-[11px] font-bold tracking-[0.09em] text-[#92400E] uppercase">
                <Lightbulb className="h-4 w-4 shrink-0" aria-hidden="true" />
                <h3>PM Takeaway &amp; Aksiyon Önerisi</h3>
              </div>
              <p className="mt-2 font-editorial text-[16.5px] leading-[1.6] font-medium text-[#141413]">
                {pm_takeaway}
              </p>
            </section>

            {/* User Reaction & Sentiment Analysis */}
            <section className="rounded-[4px] border border-[#E4DFD4] bg-[#FAF8F4] p-4 sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="section-rule-heading editorial-kicker text-[#5C5851]">
                  Kullanıcı Tepkisi &amp; Duygu Analizi
                </h3>
                <div className="flex items-center gap-2">
                  <span className="font-mono-tabular text-xs font-bold text-[#141413]">
                    %{sentimentPct}
                  </span>
                  <span
                    className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 text-[11px] font-bold ${getSentimentBadgeClass(
                      sentiment_breakdown.dominant_sentiment,
                    )}`}
                  >
                    {SENTIMENT_LABELS[sentiment_breakdown.dominant_sentiment]}
                  </span>
                </div>
              </div>

              <div className="mt-3 h-2 w-full overflow-hidden rounded-[2px] bg-[#E8E3D8]">
                <div
                  className={`h-full ${sentimentBarColor}`}
                  style={{ width: `${sentimentPct}%` }}
                />
              </div>

              <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2">
                <div>
                  <div className="flex items-center gap-1.5 text-xs font-bold text-[#991B1B]">
                    <ThumbsDown className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Öne Çıkan Şikayetler</span>
                  </div>
                  {sentiment_breakdown.top_complaints.length > 0 ? (
                    <ul className="mt-2 space-y-1.5 text-[13px] leading-relaxed text-[#3A3833]">
                      {sentiment_breakdown.top_complaints.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span
                            className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#B91C1C]"
                            aria-hidden="true"
                          />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1.5 text-xs text-[#78736A]">
                      Belirgin şikayet tespit edilmedi.
                    </p>
                  )}
                </div>

                <div>
                  <div className="flex items-center gap-1.5 text-xs font-bold text-[#065F46]">
                    <ThumbsUp className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Öne Çıkan Övgüler</span>
                  </div>
                  {sentiment_breakdown.top_praises.length > 0 ? (
                    <ul className="mt-2 space-y-1.5 text-[13px] leading-relaxed text-[#3A3833]">
                      {sentiment_breakdown.top_praises.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span
                            className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#047857]"
                            aria-hidden="true"
                          />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1.5 text-xs text-[#78736A]">
                      Belirgin övgü tespit edilmedi.
                    </p>
                  )}
                </div>
              </div>
            </section>

            {/* Untruncated Original Evidence Sources */}
            <section className="space-y-3 pt-1">
              <div className="flex items-center justify-between gap-2 border-b border-[#E4DFD4] pb-2">
                <h3 className="section-rule-heading editorial-kicker text-[#141413]">
                  Doğrulanmış Kaynaklar &amp; Orijinal Metinler ({sources.length})
                </h3>
                {loading && (
                  <span className="font-mono-tabular text-[11px] text-[#78736A]">
                    Tam metin yükleniyor...
                  </span>
                )}
              </div>

              <div className="divide-y divide-[#ECE7DD]">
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
                      className="isolated-panel py-4 first:pt-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded-[2px] border border-[#DDD7CA] bg-[#F7F5F0] px-2 py-0.5 text-xs font-bold text-[#141413]">
                            {src.source_name}
                          </span>
                          <span className="tag-stone rounded-[2px] border px-2 py-0.5 text-[10.5px] font-semibold">
                            {ITEM_TYPE_LABELS[src.item_type] ?? src.item_type}
                          </span>
                          {src.rating !== null && (
                            <span className="inline-flex items-center gap-0.5 font-mono-tabular text-xs font-bold text-[#92400E]">
                              <Star
                                className="h-3 w-3 fill-[#C27803] text-[#C27803]"
                                aria-hidden="true"
                              />
                              {src.rating}/5
                            </span>
                          )}
                        </div>
                        <time
                          dateTime={src.published_at}
                          className="font-mono-tabular text-xs text-[#78736A]"
                        >
                          {formatDateTime(src.published_at)}
                        </time>
                      </div>

                      {src.title && (
                        <h4 className="mt-2 font-display text-sm font-bold text-[#141413]">
                          {src.title}
                        </h4>
                      )}

                      {src.content && (
                        <p className="mt-1.5 whitespace-pre-line text-[13px] leading-[1.65] text-[#3A3833]">
                          {src.content}
                        </p>
                      )}

                      {(host || hnUrl) && (
                        <div className="mt-3 flex flex-wrap items-center gap-3">
                          {host && (
                            <a
                              href={src.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1.5 text-xs font-bold text-[#B91C1C] underline decoration-[#F8C7C7] underline-offset-4 hover:decoration-[#B91C1C]"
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
                              className="inline-flex items-center gap-1.5 text-xs font-bold text-[#92400E] hover:underline"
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
              </div>
            </section>
          </div>
        </div>
      </div>
    </dialog>
  );
});
