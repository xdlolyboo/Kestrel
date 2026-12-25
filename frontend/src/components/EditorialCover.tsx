import { memo, useId, useMemo } from 'react';
import {
  buildArticleArtworkSpec,
  type ArticleArtworkSpec,
} from '../lib/artwork';
import {
  SECTOR_LABELS,
  SIGNAL_TYPE_SHORT_LABELS,
  formatCompactDate,
  normalizeSentimentPercent,
} from '../lib/labels';
import type { InsightOut } from '../types/api';

export type EditorialCoverVariant = 'hero' | 'card' | 'compact' | 'banner';

interface EditorialCoverProps {
  insight: InsightOut;
  variant?: EditorialCoverVariant;
  className?: string;
  showStamp?: boolean;
}

export const EditorialCover = memo(function EditorialCover({
  insight,
  variant = 'card',
  className = '',
  showStamp = true,
}: EditorialCoverProps) {
  const uid = useId().replace(/:/g, '');
  const spec = useMemo(
    () =>
      buildArticleArtworkSpec(
        insight,
        variant === 'hero' ? 'ink' : undefined,
      ),
    [insight, variant],
  );

  const sectorLabel = insight.sector
    ? SECTOR_LABELS[insight.sector].toLocaleUpperCase('tr-TR')
    : 'REGÜLASYON';
  const signalShort = SIGNAL_TYPE_SHORT_LABELS[insight.signal_type];
  const sentimentPct = normalizeSentimentPercent(
    insight.sentiment_breakdown.sentiment_score,
  );
  const impact = Math.max(1, Math.min(5, Math.round(insight.impact_score)));

  const aspectClass =
    variant === 'hero'
      ? 'aspect-[4/3] sm:aspect-[16/11] lg:aspect-[5/4]'
      : variant === 'banner'
        ? 'aspect-[21/6] min-h-[120px]'
        : variant === 'compact'
          ? 'aspect-[16/11]'
          : 'aspect-[16/9]';

  return (
    <div
      className={`relative overflow-hidden select-none ${aspectClass} ${className}`}
      style={{ backgroundColor: spec.bg }}
      aria-hidden="true"
    >
      <svg
        viewBox="0 0 600 380"
        preserveAspectRatio="xMidYMid slice"
        className="h-full w-full"
      >
        <defs>
          <pattern
            id={`dots-${uid}`}
            width="14"
            height="14"
            patternUnits="userSpaceOnUse"
          >
            <circle
              cx="2"
              cy="2"
              r="1.15"
              fill={spec.isLightBg ? '#141413' : '#FAF8F4'}
              fillOpacity={spec.isLightBg ? '0.09' : '0.1'}
            />
          </pattern>

          <pattern
            id={`grid-${uid}`}
            width="48"
            height="48"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 48 0 L 0 0 0 48"
              fill="none"
              stroke={spec.lineColor}
              strokeWidth="0.8"
            />
          </pattern>

          <linearGradient id={`scrim-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop
              offset="0%"
              stopColor={spec.isLightBg ? '#141413' : '#0A0A0A'}
              stopOpacity="0"
            />
            <stop
              offset="55%"
              stopColor={spec.isLightBg ? '#141413' : '#0A0A0A'}
              stopOpacity={variant === 'hero' ? '0.45' : '0.14'}
            />
            <stop
              offset="100%"
              stopColor={spec.isLightBg ? '#141413' : '#0A0A0A'}
              stopOpacity={variant === 'hero' ? '0.88' : '0.42'}
            />
          </linearGradient>
        </defs>

        {/* Base paper/ink canvas */}
        <rect width="600" height="380" fill={spec.bg} />
        <rect width="600" height="380" fill={`url(#grid-${uid})`} opacity="0.65" />

        {/* Generative Swiss-Editorial Graphic Archetype (mirrored deterministically for variety) */}
        <g
          transform={
            spec.flipX ? 'translate(600 0) scale(-1 1)' : undefined
          }
        >
          <PatternLayer spec={spec} uid={uid} />
        </g>

        {/* Subtle tactile halftone grain overlay */}
        <rect width="600" height="380" fill={`url(#dots-${uid})`} />

        {/* Oversized low-opacity editorial monogram watermark */}
        {variant !== 'compact' && (
          <text
            x={spec.focalX > 50 ? '36' : '564'}
            y="108"
            textAnchor={spec.focalX > 50 ? 'start' : 'end'}
            fontFamily="'Plus Jakarta Sans', sans-serif"
            fontWeight="800"
            fontSize={variant === 'banner' ? '92' : '116'}
            letterSpacing="-0.05em"
            fill={spec.isLightBg ? '#141413' : '#FAF8F4'}
            fillOpacity={spec.isLightBg ? '0.07' : '0.09'}
          >
            {spec.monogram}
          </text>
        )}

        {/* Precision corner registration marks */}
        <g stroke={spec.lineColor} strokeWidth="1.2">
          <path d="M 18 30 L 18 18 L 30 18" fill="none" />
          <path d="M 570 18 L 582 18 L 582 30" fill="none" />
          <path d="M 18 350 L 18 362 L 30 362" fill="none" />
          <path d="M 570 362 L 582 362 L 582 350" fill="none" />
        </g>

        {/* Subtle print-edition micro stamp */}
        {(variant === 'hero' || variant === 'card') && (
          <text
            x="568"
            y="38"
            textAnchor="end"
            fontFamily="'JetBrains Mono', monospace"
            fontSize="11"
            fontWeight="600"
            letterSpacing="0.08em"
            fill={spec.isLightBg ? '#141413' : '#FAF8F4'}
            fillOpacity={spec.isLightBg ? '0.45' : '0.52'}
          >
            {spec.issueCode}
          </text>
        )}

        {/* Bottom editorial contrast scrim for readable overlay stamps */}
        {showStamp && variant !== 'compact' && (
          <rect
            x="0"
            y="130"
            width="600"
            height="250"
            fill={`url(#scrim-${uid})`}
          />
        )}
      </svg>

      {/* Top-left subtle issue/company plate */}
      {showStamp && variant === 'hero' && (
        <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 via-black/40 to-transparent p-4 pt-12 sm:p-5 sm:pt-14">
          <div className="inline-flex items-center gap-2 bg-[#B91C1C] px-2.5 py-1 text-[10px] font-bold tracking-[0.11em] text-[#FAF8F4] uppercase">
            <span>KESTREL · {sectorLabel}</span>
            <span className="opacity-65">•</span>
            <span>{formatCompactDate(insight.created_at)}</span>
          </div>

          <p className="mt-2.5 line-clamp-3 font-display text-[14px] leading-snug font-bold tracking-[-0.01em] text-[#FAF8F4] sm:text-[15px]">
            PM TAKEAWAY: {insight.pm_takeaway}
          </p>

          <div className="mt-3 flex flex-wrap items-center gap-2 font-mono-tabular text-[10.5px] font-semibold text-[#FAF8F4]/90">
            <span className="border border-white/25 bg-black/50 px-2 py-0.5">
              ETKİ {impact}/5
            </span>
            <span className="border border-white/25 bg-black/50 px-2 py-0.5">
              DUYGU %{sentimentPct}
            </span>
            {insight.correlated_version && (
              <span className="border border-white/25 bg-black/50 px-2 py-0.5">
                v{insight.correlated_version.replace(/^v/i, '')}
              </span>
            )}
            {insight.rating_delta !== null && (
              <span className="border border-red-400/50 bg-[#B91C1C]/90 px-2 py-0.5 text-white">
                {insight.rating_delta > 0
                  ? `+${insight.rating_delta.toFixed(2)}`
                  : insight.rating_delta.toFixed(2)}
                ★
              </span>
            )}
          </div>
        </div>
      )}

      {showStamp && variant === 'card' && (
        <>
          <div className="pointer-events-none absolute top-3 left-3 flex items-center gap-1.5">
            <span
              className={`px-2 py-0.5 font-sans text-[10px] font-bold tracking-[0.08em] uppercase shadow-xs ${
                spec.isLightBg
                  ? 'bg-[#141413] text-[#FAF8F4]'
                  : 'bg-[#FAF8F4]/95 text-[#141413]'
              }`}
            >
              {signalShort}
            </span>
          </div>

          <div className="pointer-events-none absolute right-3 bottom-3 flex items-center gap-1.5">
            <span className="border border-white/20 bg-[#141413]/85 px-2 py-0.5 font-mono-tabular text-[10px] font-bold text-[#FAF8F4]">
              {insight.company_name.toLocaleUpperCase('tr-TR')} · {impact}/5
            </span>
          </div>
        </>
      )}

      {showStamp && variant === 'compact' && (
        <div className="pointer-events-none absolute right-2 bottom-2">
          <span className="bg-[#141413]/85 px-1.5 py-0.5 font-mono-tabular text-[9.5px] font-bold tracking-wider text-[#FAF8F4]">
            {spec.monogram}
          </span>
        </div>
      )}

      {showStamp && variant === 'banner' && (
        <div className="pointer-events-none absolute inset-x-0 bottom-0 flex flex-wrap items-end justify-between gap-2 px-5 py-3">
          <div className="flex items-center gap-2">
            <span className="bg-[#B91C1C] px-2 py-0.5 font-mono-tabular text-[10px] font-bold tracking-[0.1em] text-white uppercase">
              {spec.issueCode}
            </span>
            <span className="bg-[#141413]/85 px-2 py-0.5 text-[10px] font-bold tracking-[0.09em] text-[#FAF8F4] uppercase">
              {sectorLabel} · {signalShort}
            </span>
          </div>
          <span className="bg-[#141413]/85 px-2 py-0.5 font-mono-tabular text-[10.5px] font-semibold text-[#FAF8F4]">
            ETKİ {impact}/5 · DUYGU %{sentimentPct}
          </span>
        </div>
      )}
    </div>
  );
});

function PatternLayer({
  spec,
  uid,
}: {
  spec: ArticleArtworkSpec;
  uid: string;
}) {
  const cx = (spec.focalX / 100) * 600;
  const cy = (spec.focalY / 100) * 380;

  switch (spec.pattern) {
    case 'architectural-slash': {
      // Echoes Mockup 3's bold Swiss architectural red/charcoal split composition
      const splitX = 220 + (spec.seed % 180);
      return (
        <g>
          {/* Right or left high-contrast crimson/brand editorial panel */}
          <rect
            x={splitX}
            y="0"
            width={600 - splitX}
            height="380"
            fill={spec.primaryShape}
            fillOpacity={spec.isLightBg ? '0.92' : '0.88'}
          />
          {/* Bold diagonal architectural shadow plane */}
          <polygon
            points={`0,380 ${splitX + 95},0 ${splitX + 210},0 ${Math.max(40, splitX - 110)},380`}
            fill={spec.surface}
            fillOpacity="0.82"
          />
          {/* Crisp intersecting architectural beam */}
          <polygon
            points={`${splitX - 90},380 ${splitX + 18},110 ${splitX + 150},110 ${splitX + 42},380`}
            fill={spec.secondaryShape}
            fillOpacity={spec.isLightBg ? '0.24' : '0.22'}
          />
          {/* Accent circle anchor */}
          <circle
            cx={splitX}
            cy={cy}
            r="68"
            fill="none"
            stroke={spec.accent}
            strokeWidth="3"
            strokeOpacity="0.85"
          />
          <line
            x1="0"
            y1={cy}
            x2="600"
            y2={cy}
            stroke={spec.lineColor}
            strokeWidth="1.2"
          />
        </g>
      );
    }

    case 'bauhaus-grid': {
      const colW = 150;
      const shift = (spec.seed % 3) * 60;
      return (
        <g>
          <rect
            x={shift}
            y="0"
            width={colW * 1.4}
            height="220"
            fill={spec.surface}
          />
          <rect
            x={shift + colW * 1.4}
            y="0"
            width={colW}
            height="190"
            fill={spec.primaryShape}
            fillOpacity="0.9"
          />
          <rect
            x={Math.max(0, 390 - shift * 0.5)}
            y="190"
            width="240"
            height="190"
            fill={spec.secondaryShape}
            fillOpacity={spec.isLightBg ? '0.2' : '0.18'}
          />
          <circle
            cx={cx}
            cy={cy}
            r="96"
            fill={spec.accent}
            fillOpacity={spec.isLightBg ? '0.86' : '0.78'}
          />
          <circle
            cx={cx + 58}
            cy={cy - 34}
            r="52"
            fill={spec.bg}
            fillOpacity="0.92"
          />
          <line
            x1={shift + colW * 1.4}
            y1="0"
            x2={shift + colW * 1.4}
            y2="380"
            stroke={spec.lineColor}
            strokeWidth="1.5"
          />
          <line
            x1="0"
            y1="190"
            x2="600"
            y2="190"
            stroke={spec.lineColor}
            strokeWidth="1.5"
          />
        </g>
      );
    }

    case 'topographic-signal': {
      const rings = [38, 74, 114, 158, 206, 258, 314];
      return (
        <g>
          <rect
            x={cx > 300 ? 0 : 340}
            y="0"
            width="260"
            height="380"
            fill={spec.surface}
            fillOpacity="0.72"
          />
          {rings.map((r, idx) => (
            <circle
              key={r}
              cx={cx}
              cy={cy}
              r={r}
              fill={idx === 0 ? spec.primaryShape : 'none'}
              stroke={idx % 2 === 0 ? spec.primaryShape : spec.accent}
              strokeWidth={idx === 1 ? '3.5' : idx === 3 ? '2' : '1.25'}
              strokeOpacity={idx === 0 ? 0.95 : Math.max(0.22, 0.85 - idx * 0.1)}
              strokeDasharray={idx === 2 ? '8 6' : undefined}
            />
          ))}
          <line
            x1={cx}
            y1="0"
            x2={cx}
            y2="380"
            stroke={spec.lineColor}
            strokeWidth="1.2"
          />
          <line
            x1="0"
            y1={cy}
            x2="600"
            y2={cy}
            stroke={spec.lineColor}
            strokeWidth="1.2"
          />
          <circle cx={cx} cy={cy} r="9" fill={spec.bg} />
        </g>
      );
    }

    case 'kinetic-bars': {
      // Data-driven Swiss editorial column chart artwork
      const startX = 48;
      const barW = 46;
      const gap = 12;
      return (
        <g>
          <rect
            x="0"
            y="240"
            width="600"
            height="140"
            fill={spec.surface}
            fillOpacity="0.65"
          />
          {spec.barHeights.map((h, idx) => {
            const barH = Math.round(h * 265);
            const x = startX + idx * (barW + gap);
            const y = 330 - barH;
            const isPeak = idx === 4 || idx === 6;
            return (
              <g key={idx}>
                <rect
                  x={x}
                  y={y}
                  width={barW}
                  height={barH}
                  fill={
                    isPeak
                      ? spec.primaryShape
                      : idx % 3 === 0
                        ? spec.accent
                        : spec.secondaryShape
                  }
                  fillOpacity={
                    isPeak ? 0.94 : spec.isLightBg ? 0.72 : 0.36
                  }
                />
                <rect
                  x={x}
                  y={y}
                  width={barW}
                  height="5"
                  fill={spec.accent}
                />
              </g>
            );
          })}
          <line
            x1="36"
            y1="330"
            x2="564"
            y2="330"
            stroke={spec.lineColor}
            strokeWidth="1.8"
          />
        </g>
      );
    }

    case 'orbital-arc': {
      return (
        <g>
          <path
            d={`M 0 380 L 0 ${Math.round(cy)} A 260 260 0 0 1 520 380 Z`}
            fill={spec.surface}
            fillOpacity="0.9"
          />
          <path
            d="M 600 0 L 600 250 A 250 250 0 0 1 350 0 Z"
            fill={spec.primaryShape}
            fillOpacity="0.9"
          />
          <circle
            cx={cx}
            cy={cy}
            r="128"
            fill="none"
            stroke={spec.accent}
            strokeWidth="20"
            strokeDasharray="240 160"
            transform={`rotate(${spec.angle} ${cx} ${cy})`}
            strokeOpacity="0.88"
          />
          <circle
            cx={cx}
            cy={cy}
            r="72"
            fill="none"
            stroke={spec.secondaryShape}
            strokeWidth="2"
            strokeOpacity="0.55"
          />
          <circle cx={cx} cy={cy} r="22" fill={spec.primaryShape} />
        </g>
      );
    }

    case 'prism-fold': {
      const midX = 240 + (spec.seed % 140);
      return (
        <g>
          <polygon
            points={`0,0 ${midX},0 ${midX - 95},380 0,380`}
            fill={spec.surface}
          />
          <polygon
            points={`${midX},0 600,0 600,210 ${midX - 40},210`}
            fill={spec.primaryShape}
            fillOpacity="0.9"
          />
          <polygon
            points={`${midX - 40},210 600,210 520,380 ${midX - 95},380`}
            fill={spec.accent}
            fillOpacity={spec.isLightBg ? '0.82' : '0.68'}
          />
          <polygon
            points={`${midX - 160},70 ${midX + 60},70 ${midX},290 ${midX - 220},290`}
            fill="none"
            stroke={spec.secondaryShape}
            strokeWidth="2.4"
            strokeOpacity="0.55"
          />
        </g>
      );
    }

    case 'ledger-matrix': {
      const cols = 6;
      const cellW = 84;
      const cellH = 74;
      const offsetX = 48;
      const offsetY = 42;
      return (
        <g>
          {spec.matrixFlags.map((active, idx) => {
            const col = idx % cols;
            const row = Math.floor(idx / cols);
            const x = offsetX + col * cellW;
            const y = offsetY + row * cellH;
            const highlight = idx === (spec.seed % 11) + 4;
            return (
              <g key={idx}>
                <rect
                  x={x + 4}
                  y={y + 4}
                  width={cellW - 8}
                  height={cellH - 8}
                  fill={
                    highlight
                      ? spec.primaryShape
                      : active
                        ? spec.surface
                        : 'transparent'
                  }
                  stroke={spec.lineColor}
                  strokeWidth="1"
                  fillOpacity={highlight ? 0.94 : active ? 0.85 : 0}
                />
                {active && (idx % 3 === 0 || highlight) && (
                  <circle
                    cx={x + cellW / 2}
                    cy={y + cellH / 2}
                    r={highlight ? 12 : 6}
                    fill={highlight ? spec.bg : spec.accent}
                    fillOpacity="0.9"
                  />
                )}
              </g>
            );
          })}
        </g>
      );
    }

    case 'duotone-waves':
    default: {
      const p = spec.wavePhase;
      const y1 = Math.round(135 + Math.sin(p) * 35);
      const y2 = Math.round(205 + Math.cos(p) * 35);
      const y3 = Math.round(265 + Math.sin(p + 1) * 30);
      return (
        <g>
          <path
            d={`M 0 ${y1} C 160 ${y1 - 85}, 320 ${y1 + 95}, 600 ${y1 - 30} L 600 380 L 0 380 Z`}
            fill={spec.surface}
            fillOpacity="0.92"
          />
          <path
            d={`M 0 ${y2} C 190 ${y2 + 75}, 370 ${y2 - 85}, 600 ${y2 + 25} L 600 380 L 0 380 Z`}
            fill={spec.primaryShape}
            fillOpacity="0.86"
          />
          <path
            d={`M 0 ${y3} C 210 ${y3 - 65}, 410 ${y3 + 65}, 600 ${y3 - 20} L 600 380 L 0 380 Z`}
            fill={spec.accent}
            fillOpacity={spec.isLightBg ? '0.68' : '0.42'}
          />
          <circle
            cx={cx}
            cy={Math.max(76, y1 - 38)}
            r="34"
            fill={spec.primaryShape}
            stroke={spec.bg}
            strokeWidth="4"
            id={`wave-sun-${uid}`}
          />
        </g>
      );
    }
  }
}
