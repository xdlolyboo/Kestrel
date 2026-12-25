import { memo, useCallback, useMemo, type MouseEvent } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  ExternalLink,
  Lightbulb,
  Scale,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-react';
import { prefetchInsightDetail } from '../lib/api';
import {
  REGION_LABELS,
  SECTOR_LABELS,
  SENTIMENT_LABELS,
  SIGNAL_TYPE_LABELS,
  TARGET_METRIC_LABELS,
  estimateReadingMinutes,
  extractHostname,
  formatCompactDate,
  getSentimentBadgeClass,
  getSignalBadgeClass,
  normalizeSentimentPercent,
} from '../lib/labels';
import type { InsightOut } from '../types/api';
import { EditorialCover } from './EditorialCover';

interface InsightCardProps {
  insight: InsightOut;
  onOpenCompany: (slug: string) => void;
  onOpenDetail?: (insight: InsightOut) => void;
  deferred?: boolean;
}

interface SourceChipItem {
  url: string;
  sourceName: string;
  hostname: string;
}

export const InsightCard = memo(function InsightCard({
  insight,
  onOpenCompany,
  onOpenDetail,
  deferred = false,
}: InsightCardProps) {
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
    evidence_snippets,
    created_at,
  } = insight;

  const isRegulatory = signal_type === 'regulatory' || sector === null;
  const hasAnomaly = correlated_version !== null || rating_delta !== null;
  const clampedImpact = Math.max(1, Math.min(5, Math.round(impact_score)));
  const sentimentPct = normalizeSentimentPercent(
    sentiment_breakdown.sentiment_score,
  );
  const readMinutes = useMemo(() => estimateReadingMinutes(insight), [insight]);
  const formattedDate = useMemo(
    () => formatCompactDate(created_at),
    [created_at],
  );

  const uniqueSources = useMemo<SourceChipItem[]>(() => {
    const seen = new Set<string>();
    const list: SourceChipItem[] = [];
    for (const snippet of evidence_snippets) {
      const url = (snippet.url || '').trim();
      const hostname = extractHostname(url);
      if (!hostname || seen.has(url)) continue;
      seen.add(url);
      list.push({
        url,
        sourceName: snippet.source_name || hostname,
        hostname,
      });
    }
    return list.slice(0, 2);
  }, [evidence_snippets]);

  const handleCardClick = useCallback(
    (event: MouseEvent<HTMLElement>) => {
      if (!onOpenDetail) return;
      const selection = window.getSelection();
      if (selection && selection.toString().trim().length > 0) return;
      const target = event.target as HTMLElement | null;
      if (target?.closest('a, button')) return;
      onOpenDetail(insight);
    },
    [insight, onOpenDetail],
  );

  const topComplaint = sentiment_breakdown.top_complaints[0];
  const topPraise = sentiment_breakdown.top_praises[0];

  return (
    <article
      onClick={handleCardClick}
      onMouseEnter={() => prefetchInsightDetail(insight.id)}
      className={`group grid grid-cols-1 gap-4 border-b border-[#E4DFD4] py-5 transition-colors hover:bg-[#FAF8F4]/80 sm:grid-cols-12 sm:gap-5 ${
        deferred ? 'deferred-story-row' : ''
      } ${onOpenDetail ? 'cursor-pointer' : ''}`}
    >
      {/* Left Algorithmic Editorial Artwork Thumbnail */}
      <div className="sm:col-span-4 lg:col-span-3">
        <div className="overflow-hidden rounded-[3px] border border-[#DFD9CC]">
          <EditorialCover
            insight={insight}
            variant="compact"
            className="transition-transform duration-300 group-hover:scale-[1.02]"
          />
        </div>
      </div>

      {/* Right Editorial Story Body */}
      <div className="flex min-w-0 flex-col justify-between sm:col-span-8 lg:col-span-9">
        <div>
          {/* Top Kicker Row */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
              {company_slug ? (
                <button
                  type="button"
                  onClick={() => onOpenCompany(company_slug)}
                  title={`${company_name} profilini aç`}
                  className="font-bold tracking-[0.04em] text-[#141413] uppercase underline-offset-2 hover:text-[#B91C1C] hover:underline"
                >
                  {company_name}
                </button>
              ) : (
                <span className="inline-flex items-center gap-1 font-bold tracking-[0.04em] text-[#991B1B] uppercase">
                  {isRegulatory && <Scale className="h-3 w-3" aria-hidden="true" />}
                  {company_name}
                </span>
              )}

              <span className="text-[#CFC8BA]" aria-hidden="true">
                ·
              </span>

              <span
                className={`inline-flex items-center rounded-[2px] border px-1.5 py-0.5 text-[10px] font-bold tracking-[0.04em] uppercase ${getSignalBadgeClass(signal_type)}`}
              >
                {SIGNAL_TYPE_LABELS[signal_type]}
              </span>

              {sector && (
                <span className="hidden text-[#78736A] sm:inline">
                  {SECTOR_LABELS[sector]}
                </span>
              )}

              {region && (
                <span className="rounded-[2px] border border-[#E4DFD4] bg-[#F7F5F0] px-1.5 py-0.5 font-mono-tabular text-[10px] font-semibold text-[#5C5851]">
                  {REGION_LABELS[region]}
                </span>
              )}

              {hasAnomaly && (
                <span className="tag-crimson inline-flex items-center gap-1 rounded-[2px] border px-1.5 py-0.5 font-mono-tabular text-[10px] font-bold">
                  <AlertTriangle className="h-2.5 w-2.5" aria-hidden="true" />
                  {correlated_version && <span>v{correlated_version.replace(/^v/i, '')}</span>}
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

            <div className="flex items-center gap-2 font-mono-tabular text-[11px] text-[#78736A]">
              <span
                className={`font-bold ${
                  clampedImpact >= 4 ? 'text-[#B91C1C]' : 'text-[#3A3833]'
                }`}
              >
                ETKİ {clampedImpact}/5
              </span>
              <span aria-hidden="true">·</span>
              <time dateTime={created_at}>{formattedDate}</time>
            </div>
          </div>

          {/* Story Headline */}
          <h3 className="mt-2 font-display text-[18px] leading-[1.25] font-bold tracking-[-0.018em] text-[#141413] sm:text-[19px]">
            {onOpenDetail ? (
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  onOpenDetail(insight);
                }}
                className="text-left transition-colors group-hover:text-[#B91C1C]"
              >
                {title}
              </button>
            ) : (
              title
            )}
          </h3>

          {/* Editorial Deck */}
          <p className="mt-1.5 line-clamp-2 text-[14px] leading-[1.6] text-[#3A3833]">
            {feature_summary}
          </p>

          {/* Warm Editorial PM Takeaway Callout */}
          <div className="takeaway-note mt-3 rounded-[3px] px-3 py-2 text-[12.5px] leading-relaxed text-[#2C2824]">
            <span className="mr-1.5 inline-flex items-center gap-1 font-bold tracking-[0.04em] text-[#92400E] uppercase">
              <Lightbulb className="h-3 w-3 shrink-0" aria-hidden="true" />
              PM Takeaway:
            </span>
            <span>{pm_takeaway}</span>
          </div>

          {/* Concise User Reaction Digest */}
          {(topComplaint || topPraise) && (
            <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11.5px] text-[#5C5851]">
              <span
                className={`inline-flex items-center rounded-[2px] border px-1.5 py-0.5 text-[10px] font-bold ${getSentimentBadgeClass(
                  sentiment_breakdown.dominant_sentiment,
                )}`}
              >
                {SENTIMENT_LABELS[sentiment_breakdown.dominant_sentiment]} %{sentimentPct}
              </span>
              {topComplaint && (
                <span className="inline-flex min-w-0 items-center gap-1 text-[#7F1D1D]">
                  <ThumbsDown className="h-3 w-3 shrink-0" aria-hidden="true" />
                  <span className="truncate max-w-[260px] sm:max-w-[340px]">
                    {topComplaint}
                  </span>
                </span>
              )}
              {topPraise && (
                <span className="inline-flex min-w-0 items-center gap-1 text-[#065F46]">
                  <ThumbsUp className="h-3 w-3 shrink-0" aria-hidden="true" />
                  <span className="truncate max-w-[220px] sm:max-w-[280px]">
                    {topPraise}
                  </span>
                </span>
              )}
            </div>
          )}
        </div>

        {/* Footer Metadata & Action Row */}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pt-2 text-[11.5px] text-[#6E6A63]">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium text-[#5C5851]">
              {TARGET_METRIC_LABELS[target_metric]?.split(' ')[0] ?? target_metric}
            </span>
            <span aria-hidden="true">·</span>
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3 w-3" aria-hidden="true" />
              {readMinutes} dk okuma
            </span>
            {uniqueSources.map((src) => (
              <a
                key={src.url}
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="inline-flex items-center gap-1 text-[#5C5851] underline decoration-[#CFC8BA] underline-offset-2 hover:text-[#141413] hover:decoration-[#141413]"
              >
                <span>{src.sourceName}</span>
                <ExternalLink className="h-2.5 w-2.5" aria-hidden="true" />
              </a>
            ))}
          </div>

          {onOpenDetail && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onOpenDetail(insight);
              }}
              className="inline-flex items-center gap-1 font-bold text-[#141413] transition-colors hover:text-[#B91C1C]"
            >
              <span>Raporu Oku</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          )}
        </div>
      </div>
    </article>
  );
});
