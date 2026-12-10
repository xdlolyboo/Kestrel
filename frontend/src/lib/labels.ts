import type {
  BusinessModel,
  DigestSector,
  DominantSentiment,
  EvidenceSnippet,
  ItemType,
  Region,
  RunStatus,
  RunType,
  Sector,
  SignalType,
  StoreType,
  TargetMetric,
} from '../types/api';

export const SECTOR_LABELS: Record<Sector, string> = {
  fintech: 'Fintech',
  gaming: 'Mobil Oyun',
  mobile_apps: 'Mobil Uygulama',
};

export const DIGEST_SECTOR_LABELS: Record<DigestSector, string> = {
  all: 'Tüm Sektörler',
  fintech: 'Fintech',
  gaming: 'Mobil Oyun',
  mobile_apps: 'Mobil Uygulama',
};

export const REGION_LABELS: Record<Region, string> = {
  tr: 'TR',
  global: 'Global',
};

export const BUSINESS_MODEL_LABELS: Record<BusinessModel, string> = {
  b2c: 'B2C',
  b2b: 'B2B',
  hybrid: 'Hibrit',
};

export const SIGNAL_TYPE_LABELS: Record<SignalType, string> = {
  feature_launch: 'Özellik Lansmanı',
  ux_friction: 'UX Sürtünmesi',
  monetization: 'Gelir Modeli',
  pricing_change: 'Fiyat / Komisyon',
  regulatory: 'Regülasyon',
  liveops: 'LiveOps',
  market_move: 'Pazar Hamlesi',
};

export const SIGNAL_TYPE_OPTIONS: SignalType[] = [
  'feature_launch',
  'ux_friction',
  'monetization',
  'pricing_change',
  'regulatory',
  'liveops',
  'market_move',
];

export const TARGET_METRIC_LABELS: Record<TargetMetric, string> = {
  Acquisition: 'Acquisition (Edinim)',
  Activation: 'Activation (Aktivasyon)',
  Retention: 'Retention (Elde Tutma)',
  Monetization: 'Monetization (Gelir)',
  Engagement: 'Engagement (Etkileşim)',
  'Trust/Compliance': 'Trust/Compliance (Güven & Uyum)',
};

export const TARGET_METRIC_OPTIONS: TargetMetric[] = [
  'Acquisition',
  'Activation',
  'Retention',
  'Monetization',
  'Engagement',
  'Trust/Compliance',
];

export const SENTIMENT_LABELS: Record<DominantSentiment, string> = {
  positive: 'Olumlu Tepki',
  mixed: 'Karışık Tepki',
  negative: 'Olumsuz Tepki',
};

export const ITEM_TYPE_LABELS: Record<ItemType, string> = {
  news: 'Haber',
  release_note: 'Sürüm Notu',
  store_review: 'Mağaza Yorumu',
  blog_post: 'Blog Yazısı',
  page_diff: 'Sayfa Diff',
  youtube_video: 'YouTube Duyurusu',
  regulatory: 'Regülasyon',
};

export const STORE_LABELS: Record<StoreType, string> = {
  play_store: 'Google Play',
  app_store: 'App Store',
};

export const RUN_TYPE_LABELS: Record<RunType, string> = {
  scrape_and_analyze: 'Tarama & Analiz',
  weekly_digest: 'Haftalık Özet',
  validate: 'Doğrulama',
};

export const RUN_STATUS_LABELS: Record<RunStatus, string> = {
  running: 'Çalışıyor',
  success: 'Başarılı',
  partial: 'Kısmi Başarı',
  failed: 'Hatalı',
};

export function getSectorBadgeClass(sector: Sector | null): string {
  if (sector === 'fintech') {
    return 'pill-emerald';
  }
  if (sector === 'gaming') {
    return 'pill-violet';
  }
  if (sector === 'mobile_apps') {
    return 'pill-sky';
  }
  return 'pill-amber';
}

export function getSignalBadgeClass(signalType: SignalType): string {
  switch (signalType) {
    case 'feature_launch':
      return 'pill-emerald';
    case 'ux_friction':
      return 'pill-rose';
    case 'monetization':
    case 'pricing_change':
      return 'pill-amber';
    case 'liveops':
      return 'pill-violet';
    case 'regulatory':
      return 'pill-sky';
    case 'market_move':
    default:
      return 'pill-neutral';
  }
}

export function getSignalColorHex(signalType: SignalType | string): string {
  switch (signalType) {
    case 'feature_launch':
      return '#22c55e';
    case 'ux_friction':
      return '#f43f5e';
    case 'monetization':
    case 'pricing_change':
      return '#f59e0b';
    case 'liveops':
      return '#a855f7';
    case 'regulatory':
      return '#38bdf8';
    case 'market_move':
    default:
      return '#a1a1aa';
  }
}

export function getSentimentBadgeClass(sentiment: DominantSentiment): string {
  switch (sentiment) {
    case 'positive':
      return 'pill-emerald';
    case 'negative':
      return 'pill-rose';
    case 'mixed':
    default:
      return 'pill-amber';
  }
}

export function getRunStatusBadgeClass(status: RunStatus): string {
  switch (status) {
    case 'success':
      return 'pill-emerald';
    case 'partial':
      return 'pill-amber';
    case 'failed':
      return 'pill-rose';
    case 'running':
    default:
      return 'pill-violet';
  }
}

const KNOWN_MODELS: Record<string, string> = {
  'gemini-2.5-flash': 'Gemini 2.5 Flash',
  'gemini-2.0-flash': 'Gemini 2.0 Flash',
  'gemini-2.0-flash-exp': 'Gemini 2.0 Flash',
  'gemini-2.5-pro': 'Gemini 2.5 Pro',
  'gemma-4-31b-it': 'Gemma 4 31B',
  'gemma-4-26b-a4b-it': 'Gemma 4 26B',
  'llama-3.3-70b-instruct': 'Llama 3.3 70B',
  'llama-3.1-8b-instruct': 'Llama 3.1 8B',
  'deepseek-r1': 'DeepSeek R1',
  'deepseek-chat': 'DeepSeek V3',
  'qwen-2.5-72b-instruct': 'Qwen 2.5 72B',
  'qwen3-32b': 'Qwen 3 32B',
};

export function formatModelLabel(modelUsed: string): string {
  const trimmed = (modelUsed ?? '').trim();
  if (!trimmed || trimmed === 'mock-analyzer' || trimmed.startsWith('mock')) {
    return 'Örnek Sentez';
  }

  const withoutProvider = trimmed.includes('/')
    ? trimmed.split('/').slice(1).join('/')
    : trimmed;
  const baseName = withoutProvider.split(':')[0].toLowerCase();

  if (KNOWN_MODELS[baseName]) {
    return KNOWN_MODELS[baseName];
  }

  return baseName
    .split(/[-_]+/)
    .filter(Boolean)
    .map((part) => {
      if (/^\d/.test(part)) return part;
      if (part.length <= 2) return part.toUpperCase();
      return part.charAt(0).toUpperCase() + part.slice(1);
    })
    .join(' ');
}

export function summarizeEvidenceCounts(
  snippets: EvidenceSnippet[],
): Array<{ type: ItemType; label: string; count: number }> {
  const counts = new Map<ItemType, number>();
  for (const snippet of snippets) {
    counts.set(snippet.item_type, (counts.get(snippet.item_type) ?? 0) + 1);
  }

  return Array.from(counts.entries()).map(([type, count]) => ({
    type,
    label: ITEM_TYPE_LABELS[type] ?? type,
    count,
  }));
}

const shortDateFormatter = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
});

const dateTimeFormatter = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
});

const compactDateFormatter = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: 'short',
});

export function formatShortDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return shortDateFormatter.format(date);
}

export function formatCompactDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return compactDateFormatter.format(date);
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return dateTimeFormatter.format(date);
}

export function formatDuration(
  startedAt: string,
  finishedAt: string | null,
): string {
  if (!finishedAt) return 'Devam ediyor';
  const start = new Date(startedAt).getTime();
  const end = new Date(finishedAt).getTime();
  if (Number.isNaN(start) || Number.isNaN(end) || end < start) return '—';
  const totalSeconds = Math.round((end - start) / 1000);
  if (totalSeconds < 60) return `${totalSeconds} sn`;
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return secs > 0 ? `${mins} dk ${secs} sn` : `${mins} dk`;
}

export function extractHostname(url?: string | null): string | null {
  if (!url) return null;
  const trimmed = url.trim();
  if (!trimmed) return null;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return null;
    }
    return parsed.hostname.replace(/^www\./i, '');
  } catch {
    return null;
  }
}
