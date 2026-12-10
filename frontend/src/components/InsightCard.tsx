import { memo, useCallback, useMemo, type MouseEvent } from 'react';
import {
  AlertTriangle,
  ChevronRight,
  ExternalLink,
  Globe,
  Lightbulb,
  Radar,
  Scale,
  Target,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-react';
import { prefetchInsightDetail } from '../lib/api';
import {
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
  summarizeEvidenceCounts,
} from '../lib/labels';
import type { InsightOut } from '../types/api';

interface InsightCardProps {
  insight: InsightOut;
  onOpenCompany: (slug: string) => void;
  onOpenDetail?: (insight: InsightOut) => void;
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
    model_used,
    created_at,
  } = insight;

  const isRegulatory = signal_type === 'regulatory' || sector === null;
  const hasAnomaly = correlated_version !== null || rating_delta !== null;
  const clampedImpact = Math.max(1, Math.min(5, Math.round(impact_score)));
  const evidenceCounts = useMemo(
    () => summarizeEvidenceCounts(evidence_snippets),
    [evidence_snippets],
  );
  const modelLabel = useMemo(() => formatModelLabel(model_used), [model_used]);
  const formattedCreatedAt = useMemo(
    () => formatDateTime(created_at),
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
    if (list.length === 0) {
      const q = encodeURIComponent(
        company_slug ? `${company_name} ${title}` : title,
      );
      list.push({
        url: `https://news.google.com/search?q=${q}`,
        sourceName: 'Google News',
        hostname: 'news.google.com',
      });
    }
    return list;
  }, [evidence_snippets, company_slug, company_name, title]);

  const handleCardClick = useCallback(
    (event: MouseEvent<HTMLElement>) => {
      if (!onOpenDetail) return;
      const selection = window.getSelection();
      if (selection && selection.toString().trim().length > 0) return;
      const target = event.target as HTMLElement | null;
      if (target?.closest('a, button, details, summary')) return;
      onOpenDetail(insight);
    },
    [insight, onOpenDetail],
  );

  const visibleSources = uniqueSources.slice(0, 3);
  const extraSourcesCount = Math.max(0, uniqueSources.length - visibleSources.length);
  const signalDotColor = getSignalColorHex(signal_type);

  // Normalize sentiment score to 0..100%
  const rawScore = sentiment_breakdown.sentiment_score;
  const normalizedScore =
    rawScore < 0 ? (rawScore + 1) / 2 : rawScore <= 1 ? rawScore : rawScore / 100;
  const sentimentPct = Math.max(0, Math.min(100, Math.round(normalizedScore * 100)));

  const leftBorderClass = isRegulatory
    ? 'border-l-amber-500'
    : sector === 'gaming'
      ? 'border-l-violet-500'
      : sector === 'mobile_apps'
        ? 'border-l-sky-500'
        : 'border-l-emerald-500';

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
    <article
      onClick={handleCardClick}
      onMouseEnter={() => prefetchInsightDetail(insight.id)}
      className={`insight-card-item rounded-xl border border-[#242428] border-l-[3px] ${leftBorderClass} bg-[#161618] p-5 transition-colors hover:border-[#32323A] sm:p-6 ${
        onOpenDetail ? 'cursor-pointer' : ''
      }`}
    >
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-2">
          {company_slug ? (
            <button
              type="button"
              onClick={() => onOpenCompany(company_slug)}
              title={`${company_name} şirket detayını aç`}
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

          {/* Glowing Dot Signal Pill */}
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

          {/* Region Pill */}
          {region && (
            <span className="pill-neutral inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-semibold">
              {REGION_LABELS[region]}
            </span>
          )}

          {/* Version / Rating Anomaly Chip */}
          {hasAnomaly && (
            <span className="pill-rose inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-semibold tabular-nums">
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

        {/* Impact Segmented 1-5 Meter & Date */}
        <div className="flex items-center gap-3">
          <div
            className="flex items-center gap-1.5"
            aria-label={`Etki skoru 5 üzerinden ${clampedImpact}`}
            title={`Etki Skoru: ${clampedImpact}/5`}
          >
            <span className="text-[10px] font-semibold tracking-wider text-[#71717A] uppercase">
              Etki
            </span>
            <div className="flex items-center gap-0.5" aria-hidden="true">
              {[1, 2, 3, 4, 5].map((step) => {
                const filled = step <= clampedImpact;
                let fillClass = 'bg-[#26262C]';
                if (filled) {
                  fillClass =
                    clampedImpact >= 4
                      ? 'bg-[#F43F5E]'
                      : clampedImpact === 3
                        ? 'bg-[#F59E0B]'
                        : 'bg-[#22C55E]';
                }
                return (
                  <span
                    key={step}
                    className={`h-2 w-3 rounded-[2px] ${fillClass}`}
                  />
                );
              })}
            </div>
            <span className="font-mono text-xs font-bold text-[#FAFAFA] tabular-nums">
              {clampedImpact}/5
            </span>
          </div>

          <time
            dateTime={created_at}
            className="text-xs text-[#71717A] tabular-nums"
          >
            {formattedCreatedAt}
          </time>
        </div>
      </div>

      {/* AI Sentez Zinciri Strip */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#242428] bg-[#111114] px-3 py-1.5">
        <div className="flex items-center gap-1.5 text-[11.5px] font-medium text-[#FAFAFA]">
          <span
            className={
              isRegulatory
                ? 'text-[#FBBF24]'
                : sector === 'gaming'
                  ? 'text-[#A78BFA]'
                  : sector === 'mobile_apps'
                    ? 'text-[#38BDF8]'
                    : 'text-[#4ADE80]'
            }
            aria-hidden="true"
          >
            ✦
          </span>
          <span>AI Sentezi</span>
          <span className="text-[#52525B]" aria-hidden="true">
            ·
          </span>
          <span className="text-[#B4B4BC]">{modelLabel}</span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {evidenceCounts.length > 0 ? (
            evidenceCounts.map((item) => (
              <span
                key={item.type}
                className="inline-flex items-center gap-1 rounded border border-[#242428] bg-[#18181C] px-2 py-0.5 text-[10.5px] font-medium text-[#B4B4BC] tabular-nums"
              >
                <span className="font-bold text-[#FAFAFA]">{item.count}</span>
                <span>{item.label}</span>
              </span>
            ))
          ) : (
            <span className="text-[11px] text-[#71717A]">
              Çoklu kaynak sentezi
            </span>
          )}
        </div>
      </div>

      {/* Headline */}
      <h3 className="mt-3.5 text-[17px] leading-snug font-semibold text-[#FAFAFA] sm:text-[18px]">
        {onOpenDetail ? (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onOpenDetail(insight);
            }}
            className="text-left transition-colors hover:text-[#4ADE80] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#4ADE80]"
          >
            {title}
          </button>
        ) : (
          title
        )}
      </h3>

      {/* What Changed + AARRR Target Metric */}
      <div className="mt-2.5 flex flex-col gap-2.5 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
        <p className="text-[14.5px] leading-relaxed text-[#C4C4CC]">
          <span className="mr-1.5 font-semibold text-[#FAFAFA]">Ne Değişti?</span>
          <span>{feature_summary}</span>
        </p>

        <span className="inline-flex w-fit shrink-0 items-center gap-1.5 rounded-full border border-[#2A2A30] bg-[#111114] px-3 py-1 text-[11px] font-semibold text-[#B4B4BC]">
          <Target className="h-3 w-3 text-[#71717A]" aria-hidden="true" />
          <span>{TARGET_METRIC_LABELS[target_metric] ?? target_metric}</span>
        </span>
      </div>

      {/* 2-Column Inner Grid: User Reaction (7 cols) + PM Takeaway (5 cols) */}
      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Left 7 Cols: User Reaction Matching */}
        <div className="rounded-xl border border-[#242428] bg-[#111114] p-4 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[10.5px] font-semibold tracking-[0.08em] text-[#71717A] uppercase">
              Kullanıcı Tepkisi Eşleşmesi
            </span>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[11px] font-medium text-[#71717A] tabular-nums">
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

          {/* Thin Sentiment Progress Bar */}
          <div
            className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-[#1C1C20]"
            role="progressbar"
            aria-valuenow={sentimentPct}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label={`Kullanıcı duygu skoru yüzde ${sentimentPct}`}
          >
            <div
              className={`h-full rounded-full transition-all duration-300 ${sentimentBarColor}`}
              style={{ width: `${sentimentPct}%` }}
            />
          </div>

          <div className="mt-3.5 grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            {/* Complaints */}
            <div>
              <div className="flex items-center gap-1.5 text-[11.5px] font-semibold text-[#FB7185]">
                <ThumbsDown className="h-3 w-3" aria-hidden="true" />
                <span>Öne Çıkan Şikayetler</span>
              </div>
              {sentiment_breakdown.top_complaints.length > 0 ? (
                <ul className="mt-2 space-y-1.5 text-[13px] leading-relaxed text-[#B4B4BC]">
                  {sentiment_breakdown.top_complaints.map((item, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span
                        className="mt-2 h-1 w-1 shrink-0 rounded-full bg-[#FB7185]"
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

            {/* Praises */}
            <div>
              <div className="flex items-center gap-1.5 text-[11.5px] font-semibold text-[#4ADE80]">
                <ThumbsUp className="h-3 w-3" aria-hidden="true" />
                <span>Öne Çıkan Övgüler</span>
              </div>
              {sentiment_breakdown.top_praises.length > 0 ? (
                <ul className="mt-2 space-y-1.5 text-[13px] leading-relaxed text-[#B4B4BC]">
                  {sentiment_breakdown.top_praises.map((item, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span
                        className="mt-2 h-1 w-1 shrink-0 rounded-full bg-[#4ADE80]"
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
        </div>

        {/* Right 5 Cols: PM Takeaway Callout */}
        <div
          className={`flex flex-col justify-between rounded-xl border p-4 lg:col-span-5 ${takeawayClass}`}
        >
          <div>
            <div className="flex items-center gap-1.5">
              <Lightbulb
                className={`h-3.5 w-3.5 shrink-0 ${takeawayIconColor}`}
                aria-hidden="true"
              />
              <span className="text-[10.5px] font-bold tracking-[0.08em] text-[#FAFAFA] uppercase">
                PM Takeaway
              </span>
            </div>
            <p className="mt-2.5 text-[13.5px] leading-relaxed text-[#E4E4E7]">
              {pm_takeaway}
            </p>
          </div>
        </div>
      </div>

      {/* Always-visible Source Links & Detail Trigger Bar */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2.5 border-t border-[#202024] pt-3.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {visibleSources.map((src) => (
            <a
              key={src.url}
              href={src.url}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              title={`${src.sourceName} (${src.hostname})`}
              className="inline-flex max-w-full items-center gap-1.5 rounded-lg border border-[#242428] bg-[#111114] px-2.5 py-1 text-[11px] font-medium text-[#B4B4BC] transition-colors hover:border-[#3A3A44] hover:bg-[#1B1B20] hover:text-[#FAFAFA]"
            >
              <Globe className="h-3 w-3 shrink-0 text-[#71717A]" aria-hidden="true" />
              <span className="truncate font-semibold text-[#FAFAFA]">
                {src.sourceName}
              </span>
              <span className="hidden text-[#71717A] sm:inline" aria-hidden="true">
                · {src.hostname}
              </span>
              <ExternalLink
                className="h-3 w-3 shrink-0 text-[#4ADE80]"
                aria-hidden="true"
              />
            </a>
          ))}
          {extraSourcesCount > 0 && (
            <span className="rounded-lg border border-[#242428] bg-[#111114] px-2 py-1 text-[11px] font-medium text-[#71717A] tabular-nums">
              +{extraSourcesCount} kaynak
            </span>
          )}
        </div>

        {onOpenDetail && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onOpenDetail(insight);
            }}
            className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-[#2A2A30] bg-[#1C1C20] px-3 py-1 text-[11.5px] font-semibold text-[#FAFAFA] transition-colors hover:border-[#3A3A44] hover:bg-[#242429]"
          >
            <span>Detayları Gör</span>
            <ChevronRight className="h-3.5 w-3.5 text-[#71717A]" aria-hidden="true" />
          </button>
        )}
      </div>
    </article>
  );
});
