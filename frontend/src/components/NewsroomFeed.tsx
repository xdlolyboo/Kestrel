import { memo, useMemo } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  Clock,
  ExternalLink,
  Lightbulb,
} from 'lucide-react';
import { prefetchInsightDetail } from '../lib/api';
import {
  REGION_LABELS,
  SECTOR_FILTER_LABELS,
  SECTOR_LABELS,
  SENTIMENT_LABELS,
  SIGNAL_TYPE_LABELS,
  estimateReadingMinutes,
  extractHostname,
  formatCompactDate,
  formatDateTime,
  getImpactLabel,
  getSentimentBadgeClass,
  getSignalBadgeClass,
  getSignalColorHex,
  normalizeSentimentPercent,
  type SectorFilter,
} from '../lib/labels';
import type {
  CompanyOut,
  FeedQueryParams,
  InsightOut,
  SignalType,
  StatsSummaryResponse,
} from '../types/api';
import { EditorialCover } from './EditorialCover';
import { InsightCard } from './InsightCard';

interface NewsroomFeedProps {
  items: InsightOut[];
  total: number;
  activeSector: SectorFilter;
  filters: FeedQueryParams;
  companies: CompanyOut[];
  stats: StatsSummaryResponse | null;
  loading: boolean;
  onSelectSignalType: (signalType?: SignalType) => void;
  onOpenCompany: (slug: string) => void;
  onOpenDetail: (insight: InsightOut) => void;
}

export const NewsroomFeed = memo(function NewsroomFeed({
  items,
  total,
  activeSector,
  filters,
  companies,
  stats,
  loading,
  onSelectSignalType,
  onOpenCompany,
  onOpenDetail,
}: NewsroomFeedProps) {
  const isFilteredView = Boolean(
    filters.q ||
      filters.company ||
      filters.signal_type ||
      filters.target_metric ||
      filters.region ||
      filters.min_impact ||
      (filters.offset ?? 0) > 0,
  );

  // Use Magazine Front-Page layout on unfiltered page 1 with >= 3 stories
  const useMagazineFrontPage = !isFilteredView && items.length >= 3;

  // Editorial front-page curation: diversify sectors & competitors above the fold on Ana Akış
  const { leadStory, editorsPicks, latestStories, featuredGrid, archiveWire } =
    useMemo(() => {
      if (!useMagazineFrontPage) {
        return {
          leadStory: null as InsightOut | null,
          editorsPicks: [] as InsightOut[],
          latestStories: [] as InsightOut[],
          featuredGrid: [] as InsightOut[],
          archiveWire: items,
        };
      }

      const usedIds = new Set<string>();

      const takeFirst = (predicate: (item: InsightOut) => boolean): InsightOut | null => {
        const found = items.find((it) => !usedIds.has(it.id) && predicate(it));
        if (found) usedIds.add(found.id);
        return found ?? null;
      };

      // 1) Lead Story: highest-impact story (prefer >=5 across feed on Ana Akış, or highest among first 6)
      const leadPool = activeSector === 'all' ? items : items.slice(0, 6);
      let bestLead = leadPool[0];
      for (const candidate of leadPool) {
        if (candidate.impact_score > bestLead.impact_score) {
          bestLead = candidate;
        }
      }
      usedIds.add(bestLead.id);

      // 2) Editor's Picks (2 stories): prefer distinct sectors & companies from the lead story
      const picks: InsightOut[] = [];
      const seenPickSectors = new Set<string | null>([bestLead.sector]);
      const seenPickCompanies = new Set<string>([bestLead.company_name]);

      while (picks.length < 2) {
        const next =
          takeFirst(
            (it) =>
              !seenPickSectors.has(it.sector) &&
              !seenPickCompanies.has(it.company_name) &&
              it.impact_score >= 4,
          ) ??
          takeFirst(
            (it) =>
              !seenPickSectors.has(it.sector) &&
              !seenPickCompanies.has(it.company_name),
          ) ??
          takeFirst((it) => !seenPickCompanies.has(it.company_name)) ??
          takeFirst(() => true);
        if (!next) break;
        picks.push(next);
        seenPickSectors.add(next.sector);
        seenPickCompanies.add(next.company_name);
      }

      // If total is compact (<= 10, e.g. Fintech vertical), keep all remaining visible cleanly
      if (items.length <= 10) {
        const remaining = items.filter((it) => !usedIds.has(it.id));
        return {
          leadStory: bestLead,
          editorsPicks: picks,
          latestStories: remaining.slice(0, 5),
          featuredGrid: remaining,
          archiveWire: [] as InsightOut[],
        };
      }

      // 3) Right-rail "Son Sinyaller" (5 stories): prefer distinct companies for scannable breadth
      const latest: InsightOut[] = [];
      const latestCompanies = new Set<string>();
      while (latest.length < 5) {
        const next =
          takeFirst((it) => !latestCompanies.has(it.company_name)) ??
          takeFirst(() => true);
        if (!next) break;
        latest.push(next);
        latestCompanies.add(next.company_name);
      }

      // 4) Mid-page "Öne Çıkan Gelişmeler" (6 cards = 2 full 3-col rows): balance across sectors & companies
      const featured: InsightOut[] = [];
      const sectorCycle: Array<string> = ['fintech', 'gaming', 'mobile_apps'];
      const featuredCompanies = new Set<string>();
      for (let i = 0; i < 6; i += 1) {
        const preferredSector =
          activeSector === 'all' ? sectorCycle[i % sectorCycle.length] : null;
        const next =
          (preferredSector
            ? takeFirst(
                (it) =>
                  it.sector === preferredSector &&
                  !featuredCompanies.has(it.company_name),
              ) ?? takeFirst((it) => it.sector === preferredSector)
            : null) ??
          takeFirst((it) => !featuredCompanies.has(it.company_name)) ??
          takeFirst(() => true);
        if (!next) break;
        featured.push(next);
        featuredCompanies.add(next.company_name);
      }

      // 5) Lower News Wire: all remaining stories in chronological order
      const wire = items.filter((it) => !usedIds.has(it.id));

      return {
        leadStory: bestLead,
        editorsPicks: picks,
        latestStories: latest,
        featuredGrid: featured,
        archiveWire: wire,
      };
    }, [items, useMagazineFrontPage, activeSector]);

  const signalBreakdown = useMemo(() => {
    const entries = Object.entries(stats?.by_signal_type ?? {})
      .filter(([, count]) => count > 0)
      .sort(([, a], [, b]) => b - a);
    const maxCount = entries[0]?.[1] ?? 1;
    return { entries, maxCount };
  }, [stats]);

  const activeCompanyObj = useMemo(
    () =>
      filters.company
        ? companies.find((c) => c.slug === filters.company) ?? null
        : null,
    [companies, filters.company],
  );

  // Focused Filtered Desk View
  if (!useMagazineFrontPage) {
    const headingTitle = activeCompanyObj
      ? `${activeCompanyObj.name} — İstihbarat Dosyası`
      : filters.q
        ? `"${filters.q}" için Arama Sonuçları`
        : filters.signal_type
          ? `${SIGNAL_TYPE_LABELS[filters.signal_type]} Sinyalleri`
          : `${SECTOR_FILTER_LABELS[activeSector]} Akışı`;

    return (
      <section
        aria-label="Filtrelenmiş sinyal akışı"
        className={`transition-opacity ${loading ? 'opacity-65' : 'opacity-100'}`}
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b-2 border-[#141413] pb-3">
          <div>
            <p className="editorial-kicker text-[#B91C1C]">
              {SECTOR_FILTER_LABELS[activeSector]} · {total} Kayıt
            </p>
            <h1 className="mt-1 font-display text-2xl font-extrabold tracking-[-0.025em] text-[#141413]">
              {headingTitle}
            </h1>
          </div>

          {activeCompanyObj && (
            <button
              type="button"
              onClick={() => onOpenCompany(activeCompanyObj.slug)}
              className="inline-flex items-center gap-1.5 rounded-sm border border-[#141413] bg-[#141413] px-3.5 py-2 text-xs font-bold text-[#FAF8F4] transition-colors hover:bg-[#B91C1C] hover:border-[#B91C1C]"
            >
              <span>Şirket Profili &amp; 30 Günlük Grafik</span>
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          )}
        </div>

        <div>
          {archiveWire.map((insight, idx) => (
            <InsightCard
              key={insight.id}
              insight={insight}
              onOpenCompany={onOpenCompany}
              onOpenDetail={onOpenDetail}
              deferred={idx >= 4}
            />
          ))}
        </div>
      </section>
    );
  }

  // Full Magazine Front Page Layout
  return (
    <div
      className={`space-y-9 transition-opacity ${loading ? 'opacity-65' : 'opacity-100'}`}
    >
      {/* ABOVE THE FOLD: Lead Story + Editor's Picks (Left 8) | The Latest + Signal Mix (Right 4) */}
      <section
        aria-label="Manşet ve son sinyaller"
        className="grid grid-cols-1 gap-8 xl:grid-cols-12"
      >
        {/* Center Lead Zone */}
        <div className="space-y-7 xl:col-span-8">
          {leadStory && (
            <LeadHeroStory
              insight={leadStory}
              onOpenCompany={onOpenCompany}
              onOpenDetail={onOpenDetail}
            />
          )}

          {/* Editor's Picks (Mockup 3 EDITOR'S PICKS —) */}
          {editorsPicks.length > 0 && (
            <div className="border-t border-[#DFD9CC] pt-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="section-rule-heading editorial-kicker text-[#141413]">
                  Editörün Seçkisi
                </h2>
                <span className="font-mono-tabular text-[11px] text-[#78736A]">
                  {SECTOR_FILTER_LABELS[activeSector]}
                </span>
              </div>

              <div className="grid grid-cols-1 gap-6 md:grid-cols-2 md:divide-x md:divide-[#E4DFD4]">
                {editorsPicks.map((story, idx) => (
                  <EditorPickCard
                    key={story.id}
                    insight={story}
                    onOpenCompany={onOpenCompany}
                    onOpenDetail={onOpenDetail}
                    className={idx === 1 ? 'md:pl-6' : ''}
                  />
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Editorial Column: Numbered "Son Sinyaller" (01–05) + Signal Distribution */}
        <aside
          aria-label="Son sinyaller ve dağılım"
          className="space-y-7 border-t border-[#DFD9CC] pt-6 xl:col-span-4 xl:border-t-0 xl:border-l xl:border-[#E4DFD4] xl:pt-0 xl:pl-6"
        >
          <div>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="section-rule-heading editorial-kicker text-[#141413]">
                Son Sinyaller
              </h2>
              <span className="font-mono-tabular text-[10.5px] font-semibold tracking-wider text-[#B91C1C] uppercase">
                Trend
              </span>
            </div>

            <ol className="divide-y divide-[#E8E3D8]">
              {latestStories.map((story, idx) => {
                const readMin = estimateReadingMinutes(story);
                const impact = Math.max(
                  1,
                  Math.min(5, Math.round(story.impact_score)),
                );
                return (
                  <li
                    key={story.id}
                    onMouseEnter={() => prefetchInsightDetail(story.id)}
                    className="group py-3.5 first:pt-1"
                  >
                    <button
                      type="button"
                      onClick={() => onOpenDetail(story)}
                      className="flex w-full items-start gap-3 text-left"
                    >
                      <span
                        className="w-7 shrink-0 font-display text-[22px] leading-none font-extrabold text-[#B91C1C]/75 tabular-nums transition-colors group-hover:text-[#B91C1C]"
                        aria-hidden="true"
                      >
                        {String(idx + 1).padStart(2, '0')}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5 text-[10.5px]">
                          <span className="font-bold tracking-[0.04em] text-[#141413] uppercase">
                            {story.company_name}
                          </span>
                          <span className="text-[#CFC8BA]" aria-hidden="true">
                            ·
                          </span>
                          <span className="font-semibold text-[#6E6A63] uppercase">
                            {SIGNAL_TYPE_LABELS[story.signal_type]}
                          </span>
                        </div>

                        <h3 className="mt-1 line-clamp-2 font-display text-[14.5px] leading-[1.3] font-bold tracking-[-0.015em] text-[#141413] transition-colors group-hover:text-[#B91C1C]">
                          {story.title}
                        </h3>

                        <div className="mt-1.5 flex items-center gap-2 font-mono-tabular text-[10.5px] text-[#78736A]">
                          <span
                            className={
                              impact >= 4
                                ? 'font-bold text-[#B91C1C]'
                                : 'font-medium text-[#5C5851]'
                            }
                          >
                            ETKİ {impact}/5
                          </span>
                          <span aria-hidden="true">·</span>
                          <span>{formatCompactDate(story.created_at)}</span>
                          <span aria-hidden="true">·</span>
                          <span>{readMin} dk</span>
                        </div>
                      </div>
                    </button>
                  </li>
                );
              })}
            </ol>
          </div>

          {/* Compact Editorial Signal Mix Bar Chart */}
          {signalBreakdown.entries.length > 0 && (
            <div className="border-t border-[#E4DFD4] pt-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="section-rule-heading editorial-kicker text-[#5C5851]">
                  Sinyal Dağılımı
                </h2>
                <span className="font-mono-tabular text-[10.5px] text-[#78736A]">
                  30 gün
                </span>
              </div>

              <div className="space-y-2.5">
                {signalBreakdown.entries.map(([type, count]) => {
                  const typed = type as SignalType;
                  const pct = Math.max(
                    10,
                    Math.round((count / signalBreakdown.maxCount) * 100),
                  );
                  const barColor = getSignalColorHex(type);
                  return (
                    <button
                      key={type}
                      type="button"
                      onClick={() => onSelectSignalType(typed)}
                      className="group block w-full text-left"
                    >
                      <div className="flex items-center justify-between text-[11.5px]">
                        <span className="font-medium text-[#3A3833] group-hover:text-[#141413]">
                          {SIGNAL_TYPE_LABELS[typed] ?? type}
                        </span>
                        <span className="font-mono-tabular font-bold text-[#141413]">
                          {count}
                        </span>
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-[1px] bg-[#EAE5DA]">
                        <div
                          className="h-full transition-all duration-300 group-hover:opacity-85"
                          style={{
                            width: `${pct}%`,
                            backgroundColor: barColor,
                          }}
                        />
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </aside>
      </section>

      {/* MID-PAGE: Featured Magazine Cards Grid (Mockup 1 & 2 Öne Çıkan Gelişmeler) */}
      {featuredGrid.length > 0 && (
        <section
          aria-label="Öne çıkan gelişmeler"
          className="border-t-2 border-[#141413] pt-6"
        >
          <div className="mb-5 flex items-baseline justify-between gap-3">
            <h2 className="section-rule-heading font-display text-[17px] font-extrabold tracking-[-0.02em] text-[#141413]">
              Öne Çıkan Gelişmeler
            </h2>
            <span className="font-mono-tabular text-[11px] font-medium text-[#78736A]">
              {featuredGrid.length} öne çıkan rapor
            </span>
          </div>

          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {featuredGrid.map((story) => (
              <FeaturedGridCard
                key={story.id}
                insight={story}
                onOpenCompany={onOpenCompany}
                onOpenDetail={onOpenDetail}
              />
            ))}
          </div>
        </section>
      )}

      {/* LOWER FOLD: Full Remaining News Wire */}
      {archiveWire.length > 0 && (
        <section
          aria-label="Tüm istihbarat akışı"
          className="border-t-2 border-[#141413] pt-6"
        >
          <div className="mb-2 flex items-baseline justify-between gap-3">
            <h2 className="section-rule-heading font-display text-[17px] font-extrabold tracking-[-0.02em] text-[#141413]">
              Tüm İstihbarat Akışı
            </h2>
            <span className="font-mono-tabular text-[11px] font-medium text-[#78736A]">
              +{archiveWire.length} haber daha
            </span>
          </div>

          <div>
            {archiveWire.map((story) => (
              <InsightCard
                key={story.id}
                insight={story}
                onOpenCompany={onOpenCompany}
                onOpenDetail={onOpenDetail}
                deferred
              />
            ))}
          </div>
        </section>
      )}
    </div>
  );
});

/** Asymmetric Magazine Lead Hero Story (Mockup 3 + Mockup 2 hybrid) */
const LeadHeroStory = memo(function LeadHeroStory({
  insight,
  onOpenCompany,
  onOpenDetail,
}: {
  insight: InsightOut;
  onOpenCompany: (slug: string) => void;
  onOpenDetail: (insight: InsightOut) => void;
}) {
  const clampedImpact = Math.max(1, Math.min(5, Math.round(insight.impact_score)));
  const sentimentPct = normalizeSentimentPercent(
    insight.sentiment_breakdown.sentiment_score,
  );
  const readMinutes = useMemo(() => estimateReadingMinutes(insight), [insight]);
  const primarySource = useMemo(() => {
    for (const s of insight.evidence_snippets) {
      const host = extractHostname(s.url);
      if (host) return { url: s.url, host, name: s.source_name || host };
    }
    return null;
  }, [insight.evidence_snippets]);

  return (
    <article
      onMouseEnter={() => prefetchInsightDetail(insight.id)}
      className="grid grid-cols-1 gap-6 md:grid-cols-12 md:items-stretch"
    >
      {/* Left Copy Column */}
      <div className="flex flex-col justify-between md:col-span-6">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="section-rule-heading editorial-kicker text-[#B91C1C]">
              Öne Çıkan · Etki {clampedImpact}/5 {getImpactLabel(clampedImpact)}
            </span>
          </div>

          <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[11.5px]">
            {insight.company_slug ? (
              <button
                type="button"
                onClick={() => onOpenCompany(insight.company_slug!)}
                className="font-bold tracking-[0.04em] text-[#141413] uppercase underline-offset-2 hover:text-[#B91C1C] hover:underline"
              >
                {insight.company_name}
              </button>
            ) : (
              <span className="font-bold tracking-[0.04em] text-[#991B1B] uppercase">
                {insight.company_name}
              </span>
            )}
            <span className="text-[#CFC8BA]" aria-hidden="true">
              ·
            </span>
            <span
              className={`inline-flex rounded-[2px] border px-1.5 py-0.5 text-[10px] font-bold tracking-[0.04em] uppercase ${getSignalBadgeClass(insight.signal_type)}`}
            >
              {SIGNAL_TYPE_LABELS[insight.signal_type]}
            </span>
            {insight.sector && (
              <span className="text-[#78736A]">
                {SECTOR_LABELS[insight.sector]}
              </span>
            )}
            {insight.region && (
              <span className="font-mono-tabular text-[10.5px] font-semibold text-[#6E6A63]">
                ({REGION_LABELS[insight.region]})
              </span>
            )}
          </div>

          {/* Big Authoritative Editorial Headline */}
          <h1 className="mt-3 font-display text-[26px] leading-[1.12] font-extrabold tracking-[-0.028em] text-[#141413] sm:text-[31px]">
            <button
              type="button"
              onClick={() => onOpenDetail(insight)}
              className="text-left transition-colors hover:text-[#B91C1C]"
            >
              {insight.title}
            </button>
          </h1>

          {/* Crisp Editorial Deck */}
          <p className="mt-3 text-[15px] leading-[1.6] text-[#3A3833]">
            {insight.feature_summary}
          </p>

          {/* Sentiment & Anomaly Metadata Line */}
          <div className="mt-3.5 flex flex-wrap items-center gap-2 text-[11.5px]">
            <span
              className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 font-semibold ${getSentimentBadgeClass(
                insight.sentiment_breakdown.dominant_sentiment,
              )}`}
            >
              {SENTIMENT_LABELS[insight.sentiment_breakdown.dominant_sentiment]} Tepki · %
              {sentimentPct}
            </span>

            {(insight.correlated_version || insight.rating_delta !== null) && (
              <span className="tag-crimson inline-flex items-center gap-1 rounded-[2px] border px-2 py-0.5 font-mono-tabular font-bold">
                <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                {insight.correlated_version && (
                  <span>v{insight.correlated_version.replace(/^v/i, '')}</span>
                )}
                {insight.rating_delta !== null && (
                  <span>
                    {insight.rating_delta > 0
                      ? `+${insight.rating_delta.toFixed(2)}`
                      : insight.rating_delta.toFixed(2)}
                    ★
                  </span>
                )}
              </span>
            )}
          </div>
        </div>

        {/* Hero CTA & Byline */}
        <div className="mt-5 space-y-3">
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => onOpenDetail(insight)}
              className="inline-flex items-center gap-2 rounded-[3px] bg-[#B91C1C] px-4 py-2.5 text-[11.5px] font-bold tracking-[0.08em] text-[#FAF8F4] uppercase transition-colors hover:bg-[#991B1B]"
            >
              <span>Detaylı Raporu Oku</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </button>

            {primarySource && (
              <a
                href={primarySource.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#5C5851] underline decoration-[#CFC8BA] underline-offset-4 hover:text-[#141413] hover:decoration-[#141413]"
              >
                <span>{primarySource.name}</span>
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2 font-mono-tabular text-[11px] text-[#78736A]">
            <time dateTime={insight.created_at}>
              {formatDateTime(insight.created_at)}
            </time>
            <span aria-hidden="true">·</span>
            <span>{insight.evidence_snippets.length || 1} kaynak kanıt</span>
            <span aria-hidden="true">·</span>
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3 w-3" aria-hidden="true" />
              {readMinutes} dk okuma
            </span>
          </div>
        </div>
      </div>

      {/* Right Swiss-Editorial Algorithmic Cover Artwork */}
      <div className="md:col-span-6">
        <button
          type="button"
          onClick={() => onOpenDetail(insight)}
          aria-label={`${insight.title} raporunu aç`}
          className="group block h-full min-h-[260px] w-full overflow-hidden rounded-[4px] border border-[#D8D2C5] text-left shadow-xs md:min-h-[340px]"
        >
          <EditorialCover
            insight={insight}
            variant="hero"
            className="h-full w-full transition-transform duration-500 group-hover:scale-[1.02]"
          />
        </button>
      </div>
    </article>
  );
});

/** Editor's Pick Horizontal Card (Mockup 3 EDITOR'S PICKS) */
const EditorPickCard = memo(function EditorPickCard({
  insight,
  onOpenCompany,
  onOpenDetail,
  className = '',
}: {
  insight: InsightOut;
  onOpenCompany: (slug: string) => void;
  onOpenDetail: (insight: InsightOut) => void;
  className?: string;
}) {
  const impact = Math.max(1, Math.min(5, Math.round(insight.impact_score)));
  return (
    <article
      onMouseEnter={() => prefetchInsightDetail(insight.id)}
      className={`group flex gap-3.5 ${className}`}
    >
      <button
        type="button"
        onClick={() => onOpenDetail(insight)}
        aria-label={`${insight.title} raporunu aç`}
        className="w-28 shrink-0 self-start overflow-hidden rounded-[3px] border border-[#DFD9CC] sm:w-32"
      >
        <EditorialCover
          insight={insight}
          variant="compact"
          className="transition-transform duration-300 group-hover:scale-[1.03]"
        />
      </button>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-1.5 text-[10px] font-bold tracking-[0.06em] uppercase">
          {insight.company_slug ? (
            <button
              type="button"
              onClick={() => onOpenCompany(insight.company_slug!)}
              className="text-[#141413] hover:text-[#B91C1C] hover:underline"
            >
              {insight.company_name}
            </button>
          ) : (
            <span className="text-[#991B1B]">{insight.company_name}</span>
          )}
          <span className="text-[#CFC8BA]" aria-hidden="true">
            ·
          </span>
          <span className="text-[#B91C1C]">
            {SIGNAL_TYPE_LABELS[insight.signal_type]}
          </span>
        </div>

        <h3 className="mt-1 line-clamp-2 font-display text-[15.5px] leading-[1.25] font-bold tracking-[-0.015em] text-[#141413]">
          <button
            type="button"
            onClick={() => onOpenDetail(insight)}
            className="text-left transition-colors group-hover:text-[#B91C1C]"
          >
            {insight.title}
          </button>
        </h3>

        <p className="mt-1.5 line-clamp-2 text-[12.5px] leading-[1.5] text-[#5C5851]">
          {insight.feature_summary}
        </p>

        <div className="mt-2 flex items-center gap-2 font-mono-tabular text-[10.5px] text-[#78736A]">
          <span className={impact >= 4 ? 'font-bold text-[#B91C1C]' : ''}>
            ETKİ {impact}/5
          </span>
          <span aria-hidden="true">·</span>
          <time dateTime={insight.created_at}>
            {formatCompactDate(insight.created_at)}
          </time>
        </div>
      </div>
    </article>
  );
});

/** Visual Magazine Card for 3-Column "Öne Çıkan Gelişmeler" Grid (Mockups 1 & 2) */
const FeaturedGridCard = memo(function FeaturedGridCard({
  insight,
  onOpenCompany,
  onOpenDetail,
}: {
  insight: InsightOut;
  onOpenCompany: (slug: string) => void;
  onOpenDetail: (insight: InsightOut) => void;
}) {
  const impact = Math.max(1, Math.min(5, Math.round(insight.impact_score)));
  const readMin = useMemo(() => estimateReadingMinutes(insight), [insight]);
  const sentimentPct = normalizeSentimentPercent(
    insight.sentiment_breakdown.sentiment_score,
  );

  return (
    <article
      onMouseEnter={() => prefetchInsightDetail(insight.id)}
      className="group flex flex-col overflow-hidden rounded-[4px] border border-[#E4DFD4] bg-white transition-colors hover:border-[#CFC8BA]"
    >
      <button
        type="button"
        onClick={() => onOpenDetail(insight)}
        aria-label={`${insight.title} raporunu aç`}
        className="block w-full overflow-hidden border-b border-[#E4DFD4] text-left"
      >
        <EditorialCover
          insight={insight}
          variant="card"
          className="transition-transform duration-300 group-hover:scale-[1.02]"
        />
      </button>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <div className="flex flex-wrap items-center justify-between gap-1.5 text-[10.5px]">
            <div className="flex items-center gap-1.5">
              {insight.company_slug ? (
                <button
                  type="button"
                  onClick={() => onOpenCompany(insight.company_slug!)}
                  className="font-bold tracking-[0.04em] text-[#141413] uppercase hover:text-[#B91C1C] hover:underline"
                >
                  {insight.company_name}
                </button>
              ) : (
                <span className="font-bold tracking-[0.04em] text-[#991B1B] uppercase">
                  {insight.company_name}
                </span>
              )}
              {insight.region && (
                <span className="font-mono-tabular text-[#8A847A]">
                  · {REGION_LABELS[insight.region]}
                </span>
              )}
            </div>

            <span
              className={`font-mono-tabular font-bold ${
                impact >= 4 ? 'text-[#B91C1C]' : 'text-[#5C5851]'
              }`}
            >
              ETKİ {impact}/5
            </span>
          </div>

          <h3 className="mt-2 line-clamp-2 font-display text-[16.5px] leading-[1.26] font-bold tracking-[-0.018em] text-[#141413]">
            <button
              type="button"
              onClick={() => onOpenDetail(insight)}
              className="text-left transition-colors group-hover:text-[#B91C1C]"
            >
              {insight.title}
            </button>
          </h3>

          <p className="mt-2 line-clamp-2 text-[13px] leading-[1.55] text-[#5C5851]">
            {insight.feature_summary}
          </p>

          <p className="mt-3 line-clamp-2 border-l-2 border-[#C27803] bg-[#FDF8EB] px-2.5 py-1.5 text-[11.5px] leading-snug text-[#3A3833]">
            <Lightbulb
              className="mr-1 inline h-3 w-3 -translate-y-0.5 text-[#B45309]"
              aria-hidden="true"
            />
            {insight.pm_takeaway}
          </p>
        </div>

        <div className="mt-3.5 flex items-center justify-between border-t border-[#EFECE4] pt-2.5 font-mono-tabular text-[10.5px] text-[#78736A]">
          <div className="flex items-center gap-1.5">
            <time dateTime={insight.created_at}>
              {formatCompactDate(insight.created_at)}
            </time>
            <span aria-hidden="true">·</span>
            <span>{readMin} dk</span>
          </div>
          <span
            className={`rounded-[2px] border px-1.5 py-0.5 text-[9.5px] font-bold ${getSentimentBadgeClass(
              insight.sentiment_breakdown.dominant_sentiment,
            )}`}
          >
            {SENTIMENT_LABELS[insight.sentiment_breakdown.dominant_sentiment]} %{sentimentPct}
          </span>
        </div>
      </div>
    </article>
  );
});
