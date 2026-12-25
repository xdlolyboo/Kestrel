import type { InsightOut, SignalType } from '../types/api';
import { normalizeSentimentPercent } from './labels';

export type ArtworkPattern =
  | 'architectural-slash'
  | 'bauhaus-grid'
  | 'topographic-signal'
  | 'kinetic-bars'
  | 'orbital-arc'
  | 'prism-fold'
  | 'ledger-matrix'
  | 'duotone-waves';

export interface EditorialPalette {
  name: string;
  ink: string;
  mid: string;
  accent: string;
  accentSoft: string;
  paper: string;
  paperTint: string;
  badgeBg: string;
  badgeText: string;
  monogram?: string;
}

export interface ArticleArtworkSpec {
  seed: number;
  pattern: ArtworkPattern;
  polarity: 'ink' | 'paper' | 'duotone';
  bg: string;
  surface: string;
  primaryShape: string;
  secondaryShape: string;
  accent: string;
  lineColor: string;
  textOnBg: string;
  mutedOnBg: string;
  isLightBg: boolean;
  monogram: string;
  angle: number;
  focalX: number;
  focalY: number;
  barHeights: number[];
  matrixFlags: boolean[];
  wavePhase: number;
  issueCode: string;
  flipX: boolean;
}

const ALL_PATTERNS: ArtworkPattern[] = [
  'architectural-slash',
  'bauhaus-grid',
  'topographic-signal',
  'kinetic-bars',
  'orbital-arc',
  'prism-fold',
  'ledger-matrix',
  'duotone-waves',
];

const CURATED_COMPANY_PALETTES: Record<string, EditorialPalette> = {
  papara: {
    name: 'Papara Noir',
    ink: '#171619',
    mid: '#2C2830',
    accent: '#C8232C',
    accentSoft: '#E55353',
    paper: '#F4EFE7',
    paperTint: '#EAE2D6',
    badgeBg: '#171619',
    badgeText: '#FFFFFF',
    monogram: 'PP',
  },
  midas: {
    name: 'Midas Cobalt',
    ink: '#14213D',
    mid: '#233B6E',
    accent: '#2563EB',
    accentSoft: '#D97706',
    paper: '#F1F4F9',
    paperTint: '#E2E9F4',
    badgeBg: '#1D4ED8',
    badgeText: '#FFFFFF',
    monogram: 'MD',
  },
  iyzico: {
    name: 'iyzico Cerulean',
    ink: '#0F294A',
    mid: '#19457A',
    accent: '#0284C7',
    accentSoft: '#EA580C',
    paper: '#EFF6FA',
    paperTint: '#DFEEF7',
    badgeBg: '#0369A1',
    badgeText: '#FFFFFF',
    monogram: 'IY',
  },
  revolut: {
    name: 'Revolut Slate',
    ink: '#151922',
    mid: '#262E3D',
    accent: '#E11D48',
    accentSoft: '#3B82F6',
    paper: '#F3F4F6',
    paperTint: '#E4E7EC',
    badgeBg: '#18181B',
    badgeText: '#FFFFFF',
    monogram: 'RV',
  },
  robinhood: {
    name: 'Robinhood Botanical',
    ink: '#11281E',
    mid: '#1E4635',
    accent: '#059669',
    accentSoft: '#D97706',
    paper: '#EFF6F1',
    paperTint: '#DFEDE4',
    badgeBg: '#047857',
    badgeText: '#FFFFFF',
    monogram: 'RH',
  },
  stripe: {
    name: 'Stripe Indigo',
    ink: '#1C1A42',
    mid: '#312E7A',
    accent: '#6366F1',
    accentSoft: '#EC4899',
    paper: '#F3F3FA',
    paperTint: '#E5E5F5',
    badgeBg: '#4338CA',
    badgeText: '#FFFFFF',
    monogram: 'ST',
  },
  klarna: {
    name: 'Klarna Rose',
    ink: '#291520',
    mid: '#4A2438',
    accent: '#DB2777',
    accentSoft: '#F59E0B',
    paper: '#FAF1F5',
    paperTint: '#F2E0E8',
    badgeBg: '#9D174D',
    badgeText: '#FFFFFF',
    monogram: 'KL',
  },
  nays: {
    name: 'Nays Sapphire',
    ink: '#14223B',
    mid: '#233A63',
    accent: '#D97706',
    accentSoft: '#2563EB',
    paper: '#F4F5F8',
    paperTint: '#E6E9F0',
    badgeBg: '#1E3A8A',
    badgeText: '#FFFFFF',
    monogram: 'NY',
  },
  nubank: {
    name: 'Nubank Aubergine',
    ink: '#2A123E',
    mid: '#4B216E',
    accent: '#9333EA',
    accentSoft: '#E11D48',
    paper: '#F7F2FA',
    paperTint: '#ECE0F5',
    badgeBg: '#6B21A8',
    badgeText: '#FFFFFF',
    monogram: 'NU',
  },
  param: {
    name: 'Param Burgundy',
    ink: '#2D1418',
    mid: '#4E2229',
    accent: '#DC2626',
    accentSoft: '#D97706',
    paper: '#FAF3F3',
    paperTint: '#F2E3E3',
    badgeBg: '#991B1B',
    badgeText: '#FFFFFF',
    monogram: 'PR',
  },
  sipay: {
    name: 'Sipay Plum',
    ink: '#1E1734',
    mid: '#352A5C',
    accent: '#7C3AED',
    accentSoft: '#0EA5E9',
    paper: '#F5F3FA',
    paperTint: '#E8E3F5',
    badgeBg: '#5B21B6',
    badgeText: '#FFFFFF',
    monogram: 'SP',
  },
  wise: {
    name: 'Wise Cedar',
    ink: '#152A1D',
    mid: '#254733',
    accent: '#65A30D',
    accentSoft: '#0D9488',
    paper: '#F3F7F0',
    paperTint: '#E4EDD9',
    badgeBg: '#166534',
    badgeText: '#FFFFFF',
    monogram: 'WS',
  },
  'dream-games': {
    name: 'Dream Royal',
    ink: '#1A1F3D',
    mid: '#2E376B',
    accent: '#D97706',
    accentSoft: '#DC2626',
    paper: '#FAF6EE',
    paperTint: '#F0E6D4',
    badgeBg: '#B45309',
    badgeText: '#FFFFFF',
    monogram: 'DG',
  },
  peak: {
    name: 'Peak Vermilion',
    ink: '#241B2D',
    mid: '#3E2E4E',
    accent: '#EA580C',
    accentSoft: '#E11D48',
    paper: '#FAF4F0',
    paperTint: '#F2E4DC',
    badgeBg: '#C2410C',
    badgeText: '#FFFFFF',
    monogram: 'PK',
  },
  supercell: {
    name: 'Supercell Teal',
    ink: '#102830',
    mid: '#1C4452',
    accent: '#D97706',
    accentSoft: '#0284C7',
    paper: '#F1F6F8',
    paperTint: '#DFEBEE',
    badgeBg: '#0F766E',
    badgeText: '#FFFFFF',
    monogram: 'SC',
  },
  scopely: {
    name: 'Scopely Berry',
    ink: '#2A1527',
    mid: '#4B2445',
    accent: '#E11D48',
    accentSoft: '#9333EA',
    paper: '#FAF2F6',
    paperTint: '#F0DFEA',
    badgeBg: '#9D174D',
    badgeText: '#FFFFFF',
    monogram: 'SL',
  },
  'moon-active': {
    name: 'Moon Ochre',
    ink: '#261E13',
    mid: '#453620',
    accent: '#CA8A04',
    accentSoft: '#EA580C',
    paper: '#FAF7EE',
    paperTint: '#EFE7D3',
    badgeBg: '#A16207',
    badgeText: '#FFFFFF',
    monogram: 'MA',
  },
  habby: {
    name: 'Habby Terracotta',
    ink: '#1F261D',
    mid: '#344130',
    accent: '#EA580C',
    accentSoft: '#16A34A',
    paper: '#F7F5EE',
    paperTint: '#EAE5D6',
    badgeBg: '#C2410C',
    badgeText: '#FFFFFF',
    monogram: 'HB',
  },
  amanotes: {
    name: 'Amanotes Acoustic',
    ink: '#0F252D',
    mid: '#1C414E',
    accent: '#0891B2',
    accentSoft: '#E11D48',
    paper: '#EFF7F9',
    paperTint: '#DCEEF2',
    badgeBg: '#0E7490',
    badgeText: '#FFFFFF',
    monogram: 'AM',
  },
  codeway: {
    name: 'Codeway Forest',
    ink: '#15241E',
    mid: '#243E34',
    accent: '#16A34A',
    accentSoft: '#D97706',
    paper: '#F1F6F3',
    paperTint: '#E0ECE5',
    badgeBg: '#15803D',
    badgeText: '#FFFFFF',
    monogram: 'CW',
  },
  hubx: {
    name: 'HubX Cobalt',
    ink: '#131D36',
    mid: '#223460',
    accent: '#0284C7',
    accentSoft: '#6366F1',
    paper: '#F1F5FA',
    paperTint: '#DFE8F5',
    badgeBg: '#1D4ED8',
    badgeText: '#FFFFFF',
    monogram: 'HX',
  },
  'mad-duck': {
    name: 'Mad Duck Espresso',
    ink: '#261B13',
    mid: '#443022',
    accent: '#D97706',
    accentSoft: '#DC2626',
    paper: '#FAF5EF',
    paperTint: '#EFE4D6',
    badgeBg: '#B45309',
    badgeText: '#FFFFFF',
    monogram: 'MD',
  },
  'bending-spoons': {
    name: 'Bending Spoons Swiss',
    ink: '#1A181A',
    mid: '#332E32',
    accent: '#B91C1C',
    accentSoft: '#D97706',
    paper: '#F8F4EF',
    paperTint: '#ECE4DA',
    badgeBg: '#B91C1C',
    badgeText: '#FFFFFF',
    monogram: 'BS',
  },
  duolingo: {
    name: 'Duolingo Meadow',
    ink: '#132D1B',
    mid: '#204C2E',
    accent: '#16A34A',
    accentSoft: '#EAB308',
    paper: '#F1F8F1',
    paperTint: '#DFEFDF',
    badgeBg: '#15803D',
    badgeText: '#FFFFFF',
    monogram: 'DL',
  },
  openai: {
    name: 'OpenAI Editorial',
    ink: '#1B1C1E',
    mid: '#32353A',
    accent: '#D97706',
    accentSoft: '#0D9488',
    paper: '#F6F4EE',
    paperTint: '#EAE6DB',
    badgeBg: '#27272A',
    badgeText: '#FFFFFF',
    monogram: 'AI',
  },
};

const FALLBACK_SWISS_PALETTES: EditorialPalette[] = [
  {
    name: 'Bauhaus Crimson',
    ink: '#191817',
    mid: '#33302E',
    accent: '#B91C1C',
    accentSoft: '#D97706',
    paper: '#F7F3EC',
    paperTint: '#EAE2D5',
    badgeBg: '#B91C1C',
    badgeText: '#FFFFFF',
  },
  {
    name: 'FT Salmon Ink',
    ink: '#241B19',
    mid: '#42302C',
    accent: '#C2410C',
    accentSoft: '#0F766E',
    paper: '#FBF1E8',
    paperTint: '#F2E0D0',
    badgeBg: '#9A3412',
    badgeText: '#FFFFFF',
  },
  {
    name: 'Monocle Olive',
    ink: '#1E2419',
    mid: '#35402C',
    accent: '#B45309',
    accentSoft: '#15803D',
    paper: '#F5F6EF',
    paperTint: '#E6E8DA',
    badgeBg: '#3F6212',
    badgeText: '#FFFFFF',
  },
  {
    name: 'Economist Navy',
    ink: '#122038',
    mid: '#203860',
    accent: '#DC2626',
    accentSoft: '#2563EB',
    paper: '#F1F4F8',
    paperTint: '#E0E7F0',
    badgeBg: '#1E3A8A',
    badgeText: '#FFFFFF',
  },
  {
    name: 'Kyoto Indigo',
    ink: '#181E30',
    mid: '#2B3656',
    accent: '#0891B2',
    accentSoft: '#D97706',
    paper: '#F2F5F8',
    paperTint: '#E2E9F0',
    badgeBg: '#1E40AF',
    badgeText: '#FFFFFF',
  },
  {
    name: 'Sienna Slate',
    ink: '#221C1B',
    mid: '#3E3330',
    accent: '#B91C1C',
    accentSoft: '#0D9488',
    paper: '#F8F3EE',
    paperTint: '#ECE2D8',
    badgeBg: '#7C2D12',
    badgeText: '#FFFFFF',
  },
  {
    name: 'Nordic Teal',
    ink: '#112529',
    mid: '#1E4047',
    accent: '#0F766E',
    accentSoft: '#EA580C',
    paper: '#F0F6F6',
    paperTint: '#DEEBEB',
    badgeBg: '#115E59',
    badgeText: '#FFFFFF',
  },
  {
    name: 'Burgundy Brass',
    ink: '#2A141A',
    mid: '#4B242F',
    accent: '#9F1239',
    accentSoft: '#B45309',
    paper: '#FAF3F4',
    paperTint: '#F0E1E4',
    badgeBg: '#881337',
    badgeText: '#FFFFFF',
  },
];

const REGULATORY_PALETTE: EditorialPalette = {
  name: 'Regulatory Gazette',
  ink: '#261417',
  mid: '#452328',
  accent: '#B91C1C',
  accentSoft: '#B45309',
  paper: '#FAF5EC',
  paperTint: '#EEE5D4',
  badgeBg: '#991B1B',
  badgeText: '#FFFFFF',
  monogram: 'RG',
};

/** Fast deterministic FNV-1a 32-bit hash */
export function hashString(input: string): number {
  let hash = 0x811c9dc5;
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }
  return hash >>> 0;
}

/** Deterministic Mulberry32 PRNG */
export function createRng(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function getCompanyMonogram(name: string, slug?: string | null): string {
  if (slug && CURATED_COMPANY_PALETTES[slug]?.monogram) {
    return CURATED_COMPANY_PALETTES[slug].monogram!;
  }
  const clean = name.replace(/[^a-zA-Z0-9ğüşıöçĞÜŞİÖÇ\s]/g, '').trim();
  if (!clean) return 'KS';
  const words = clean.split(/\s+/).filter(Boolean);
  if (words.length >= 2) {
    return (words[0][0] + words[1][0]).toLocaleUpperCase('tr-TR');
  }
  return clean.slice(0, 2).toLocaleUpperCase('tr-TR');
}

export function getCompanyBrandBadge(
  slug: string | null | undefined,
  name: string,
): { bg: string; text: string; monogram: string } {
  if (slug && CURATED_COMPANY_PALETTES[slug]) {
    const p = CURATED_COMPANY_PALETTES[slug];
    return {
      bg: p.badgeBg,
      text: p.badgeText,
      monogram: p.monogram ?? getCompanyMonogram(name, slug),
    };
  }
  const h = hashString(slug || name);
  const p = FALLBACK_SWISS_PALETTES[h % FALLBACK_SWISS_PALETTES.length];
  return {
    bg: p.badgeBg,
    text: p.badgeText,
    monogram: getCompanyMonogram(name, slug),
  };
}

function getSignalAccentOverride(
  signalType: SignalType,
  fallbackAccent: string,
): string {
  if (signalType === 'ux_friction') return '#C81E1E';
  if (signalType === 'regulatory') return '#B45309';
  return fallbackAccent;
}

export function buildArticleArtworkSpec(
  insight: InsightOut,
  forcePolarity?: 'ink' | 'paper' | 'duotone',
): ArticleArtworkSpec {
  const seedKey = `${insight.id}|${insight.title}|${insight.company_slug ?? 'radar'}`;
  const seed = hashString(seedKey);
  const rng = createRng(seed);

  const isRegulatory =
    insight.signal_type === 'regulatory' || insight.sector === null;

  const basePalette = isRegulatory
    ? REGULATORY_PALETTE
    : insight.company_slug && CURATED_COMPANY_PALETTES[insight.company_slug]
      ? CURATED_COMPANY_PALETTES[insight.company_slug]
      : FALLBACK_SWISS_PALETTES[
          hashString(insight.company_slug || insight.company_name) %
            FALLBACK_SWISS_PALETTES.length
        ];

  // Pick one of 8 editorial archetypes; weight slightly by signal type so visuals subtly express topic
  const patternPool: ArtworkPattern[] =
    insight.signal_type === 'ux_friction'
      ? ['architectural-slash', 'prism-fold', 'bauhaus-grid', 'kinetic-bars', 'ledger-matrix']
      : insight.signal_type === 'pricing_change' || insight.signal_type === 'monetization'
        ? ['kinetic-bars', 'ledger-matrix', 'bauhaus-grid', 'prism-fold', 'architectural-slash']
        : insight.signal_type === 'feature_launch'
          ? ['orbital-arc', 'topographic-signal', 'duotone-waves', 'bauhaus-grid', 'prism-fold']
          : insight.signal_type === 'regulatory'
            ? ['ledger-matrix', 'architectural-slash', 'bauhaus-grid', 'prism-fold']
            : ALL_PATTERNS;

  const pattern = patternPool[Math.floor(rng() * patternPool.length)];

  // Alternate polarity across articles so consecutive stories from the same company look completely unique
  const polarityRoll = rng();
  const polarity: 'ink' | 'paper' | 'duotone' =
    forcePolarity ??
    (polarityRoll < 0.42 ? 'ink' : polarityRoll < 0.78 ? 'paper' : 'duotone');

  const accent = getSignalAccentOverride(insight.signal_type, basePalette.accent);
  const sentimentPct = normalizeSentimentPercent(
    insight.sentiment_breakdown.sentiment_score,
  );
  const impact = Math.max(1, Math.min(5, Math.round(insight.impact_score)));

  // Data-driven bar heights incorporating real impact, sentiment, and evidence volume
  const barHeights = Array.from({ length: 9 }, (_, i) => {
    const base =
      i === 4
        ? 0.42 + impact * 0.1
        : i === 2
          ? 0.25 + (sentimentPct / 100) * 0.55
          : 0.2 + rng() * 0.68;
    return Math.max(0.18, Math.min(0.94, base));
  });

  // 4x6 Swiss grid activation flags
  const matrixFlags = Array.from({ length: 24 }, () => rng() > 0.58);

  const issueNumber = ((seed % 89) + 10).toString();
  const monogram = getCompanyMonogram(insight.company_name, insight.company_slug);
  const flipX = (seed & 1) === 1;

  if (polarity === 'paper') {
    return {
      seed,
      pattern,
      polarity,
      bg: basePalette.paper,
      surface: basePalette.paperTint,
      primaryShape: basePalette.ink,
      secondaryShape: basePalette.mid,
      accent,
      lineColor: 'rgba(20, 20, 19, 0.14)',
      textOnBg: '#141413',
      mutedOnBg: '#5C5851',
      isLightBg: true,
      monogram,
      angle: Math.round(18 + rng() * 28),
      focalX: Math.round(28 + rng() * 44),
      focalY: Math.round(25 + rng() * 48),
      barHeights,
      matrixFlags,
      wavePhase: rng() * Math.PI * 2,
      issueCode: `KS-${issueNumber}`,
      flipX,
    };
  }

  if (polarity === 'duotone') {
    return {
      seed,
      pattern,
      polarity,
      bg: basePalette.mid,
      surface: basePalette.ink,
      primaryShape: basePalette.paper,
      secondaryShape: accent,
      accent: basePalette.accentSoft,
      lineColor: 'rgba(250, 248, 244, 0.18)',
      textOnBg: '#FAF8F4',
      mutedOnBg: 'rgba(250, 248, 244, 0.72)',
      isLightBg: false,
      monogram,
      angle: Math.round(20 + rng() * 32),
      focalX: Math.round(25 + rng() * 50),
      focalY: Math.round(24 + rng() * 50),
      barHeights,
      matrixFlags,
      wavePhase: rng() * Math.PI * 2,
      issueCode: `KS-${issueNumber}`,
      flipX,
    };
  }

  // 'ink' polarity (Deep charcoal/brand dark poster with vivid crimson/brand accent & cream typography)
  return {
    seed,
    pattern,
    polarity,
    bg: basePalette.ink,
    surface: basePalette.mid,
    primaryShape: accent,
    secondaryShape: basePalette.paperTint,
    accent: basePalette.accentSoft,
    lineColor: 'rgba(250, 248, 244, 0.14)',
    textOnBg: '#FAF8F4',
    mutedOnBg: 'rgba(250, 248, 244, 0.68)',
    isLightBg: false,
    monogram,
    angle: Math.round(16 + rng() * 30),
    focalX: Math.round(30 + rng() * 42),
    focalY: Math.round(26 + rng() * 46),
    barHeights,
    matrixFlags,
    wavePhase: rng() * Math.PI * 2,
    issueCode: `KS-${issueNumber}`,
    flipX,
  };
}
