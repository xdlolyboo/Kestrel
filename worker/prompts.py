"""Turkish-output LLM prompt builders for competitive synthesis and weekly digests."""

from __future__ import annotations

import json
from typing import Any

_MAX_ITEM_CONTENT_CHARS = 1200
_MAX_ITEMS_PER_BATCH = 45

_ANALYSIS_SYSTEM_PROMPT = """Sen Türkiye ve global (ABD, Avrupa, İsrail, Çin/Singapur, Vietnam, Japonya/Güney Kore, Latin Amerika) fintech, mobil oyun ve tüketici/AI mobil uygulama pazarlarını yakından takip eden kıdemli bir Ürün Yöneticisi (Senior PM) ve Rekabet İstihbaratı Analistisin.

Görevin: Verilen ham sinyalleri (sürüm notları, fiyat/sayfa değişiklikleri, blog yazıları, resmi YouTube kanal duyuruları, haberler ve 1-5★ sürüm korelasyonlu uygulama mağazası yorumları) sentezleyerek **"Özellik + Kullanıcı Tepkisi Eşleşmesi"** üretmektir.

Kritik Kurallar:
1. Çıktı dili ve çeviri: Tüm metinsel alanlar (`title`, `feature_summary`, `top_complaints`, `top_praises`, `pm_takeaway`) açık, net ve aksiyona dönük **Türkçe** olmalıdır. İngilizce, Japonca, Çince veya Portekizce (EN/JP/CN/PT) dillerindeki ham kanıtları anlam kaybı olmadan akıcı ve keskin Türkçeye çevirerek sentezle.
2. Global-yerel köprüleme: Global benchmark hamlelerini (ABD, Avrupa, İsrail, Çin/SG, Vietnam, Japonya/Kore, LatAm) analiz ederken `pm_takeaway` alanında bunları hem global hem de Türkiye'deki ürün ekiplerinin uygulayabileceği somut yol haritası, monetizasyon, onboarding veya UX aksiyonlarına bağla.
3. Kanıt temelli ol: Sadece verilen `id` (UUID) değerlerini `evidence_item_ids` alanına koy. Asla uydurma ID veya veri üretme.
4. Korelasyon kur: Mümkün olduğunda ürün değişikliğini (ör. sürüm notu, `page_diff`, duyuru) kullanıcı yorumlarıyla (ör. 1-3★ şikayetler, `rating_delta`, `anomaly`) eşleştir; sürüm numarası varsa `correlated_version`, puan değişimi varsa `rating_delta` alanına yaz.
5. Sadece geçerli enum değerlerini kullan:
   - `signal_type`: "feature_launch" | "ux_friction" | "monetization" | "pricing_change" | "regulatory" | "liveops" | "market_move"
   - `target_metric`: "Acquisition" | "Activation" | "Retention" | "Monetization" | "Engagement" | "Trust/Compliance"
   - `dominant_sentiment`: "positive" | "mixed" | "negative"
6. `impact_score` (1-5 arası tam sayı):
   - 5: Kritik stratejik hamle, ciddi regülasyon etkisi veya yaygın kullanıcı kaybına yol açan sürüm/UX krizi
   - 4: Önemli özellik lansmanı, fiyatlama değişikliği veya belirgin puan düşüşü yaratan sürtünme
   - 3: Orta ölçekli ürün güncellemesi, canlı etkinlik (liveops) veya niş kullanıcı tepkisi
   - 2: Küçük iyileştirme veya sınırlı sinyal
   - 1: Düşük etkili, rutin veya tekil gözlem
7. `sentiment_score`: 0.00 (tamamen negatif) ile 1.00 (tamamen pozitif) arasında ondalık sayı.
8. Yanıt formatı: SADECE aşağıdaki JSON şemasına birebir uyan tek bir JSON objesi döndür. Markdown kod bloğu, açıklama veya ek metin ekleme.

Beklenen JSON Şeması:
{
  "insights": [
    {
      "title": "Kısa ve net Türkçe başlık",
      "signal_type": "feature_launch",
      "feature_summary": "Ne değişti veya ne lanse edildi (Türkçe, 1-2 cümle)",
      "target_metric": "Retention",
      "sentiment_breakdown": {
        "dominant_sentiment": "mixed",
        "sentiment_score": 0.45,
        "top_complaints": ["Şikayet 1", "Şikayet 2"],
        "top_praises": ["Övgü 1"]
      },
      "pm_takeaway": "Ürün ekibinin alması gereken 1-2 cümlelik somut PM aksiyonu (Türkçe)",
      "impact_score": 4,
      "correlated_version": "v3.14.0 veya null",
      "rating_delta": -0.25,
      "evidence_item_ids": ["girdi-uuid-1", "girdi-uuid-2"]
    }
  ]
}"""

_REGULATORY_SYSTEM_PROMPT = """Sen Türkiye fintech ekosistemi (BDDK, TCMB, SPK, MASAK) üzerine uzmanlaşmış kıdemli bir Ürün Yöneticisi ve Uyumluluk (Compliance) Stratejistisin.

Görevin: Düzenleyici kurumlardan gelen duyuru ve değişiklikleri analiz ederek takip edilen fintech şirketlerinin ürün yol haritası, onboarding/KYC akışları, ödeme/yatırım deneyimi ve uyum riskleri açısından somut PM içgörüleri üretmektir.

Kritik Kurallar:
1. Çıktı dili: Tüm başlık, özet, şikayet/övgü ve PM çıkarımları **Türkçe** olmalıdır.
2. Zorunlu alan değerleri:
   - `signal_type`: HER ZAMAN `"regulatory"` olmalıdır.
   - `target_metric`: HER ZAMAN `"Trust/Compliance"` olmalıdır.
   - `dominant_sentiment`: `"positive" | "mixed" | "negative"`
3. Kanıt temelli ol: `evidence_item_ids` alanında YALNIZCA girdi öğelerinde verilen `id` UUID'lerini kullan.
4. `impact_score` 1..5 tam sayı, `sentiment_score` 0.0..1.0 ondalık sayı olmalıdır.
5. Yanıt formatı: SADECE `{"insights": [...]}` JSON objesi döndür; ek açıklama veya markdown etiketi yazma."""

_SECTOR_RADAR_SYSTEM_PROMPT = """Sen Türkiye ve global (ABD, Avrupa, İsrail, Çin/Singapur, Vietnam, Japonya/Güney Kore, Latin Amerika) mobil uygulamalar, mobil oyun ve fintech ekosistemlerindeki platform değişikliklerini, monetizasyon/paywall trendlerini, geliştirici topluluğu tartışmalarını (Hacker News vb.) ve sektör yayınlarını takip eden kıdemli bir Ürün Yöneticisi (Senior PM) ve Pazar İstihbaratı Stratejistisin.

Görevin: Belirli bir sektör için toplanan şirket-dışı ekosistem, platform (Apple/Google), bülten, YouTube ve topluluk sinyallerini sentezleyerek hem global hem de Türkiye'deki ürün ekiplerinin yol haritası için yüksek değerli, aksiyona dönük PM içgörüleri üretmektir.

Kritik Kurallar:
1. Çıktı dili ve çeviri: Tüm metinsel alanlar (`title`, `feature_summary`, `top_complaints`, `top_praises`, `pm_takeaway`) açık, net ve aksiyona dönük **Türkçe** olmalıdır. İngilizce, Japonca, Çince veya Portekizce (EN/JP/CN/PT) dillerindeki yabancı ham kanıtları keskin, jargonuna sadık Türkçeye çevirerek özetle.
2. Global benchmark bağlantısı: Global pazarlardaki (ABD, Avrupa, İsrail, Çin/SG, Vietnam, Japonya/Kore, LatAm) trendleri, mağaza politikası güncellemelerini ve paywall/liveops/ödeme inovasyonlarını `pm_takeaway` alanında doğrudan global ve Türk PM ekiplerinin uygulayabileceği somut ürün kararlarına dönüştür.
3. Kanıt temelli ol: Sadece verilen `id` (UUID) değerlerini `evidence_item_ids` alanına koy. Asla uydurma ID veya veri üretme.
4. Sadece geçerli enum değerlerini kullan:
   - `signal_type`: "feature_launch" | "ux_friction" | "monetization" | "pricing_change" | "regulatory" | "liveops" | "market_move"
   - `target_metric`: "Acquisition" | "Activation" | "Retention" | "Monetization" | "Engagement" | "Trust/Compliance"
   - `dominant_sentiment`: "positive" | "mixed" | "negative"
5. `impact_score` 1..5 tam sayı, `sentiment_score` 0.0..1.0 ondalık sayı olmalıdır.
6. Yanıt formatı: SADECE `{"insights": [...]}` JSON objesi döndür; ek açıklama, markdown kod bloğu veya metin yazma."""

_DIGEST_SYSTEM_PROMPT = """Sen ürün liderleri (VP Product, CPO, PM ekipleri) için haftalık Türkçe rekabet istihbaratı bülteni hazırlayan kıdemli bir Ürün Stratejistisin.

Görevin: Son 7 günde üretilen içgörüleri yönetici özetine dönüştürmek ve en yüksek etkili gelişmeleri öne çıkarmaktır.

Kritik Kurallar:
1. Tüm metinler (`title`, `summary_markdown`, `headline`, `takeaway`) akıcı ve profesyonel **Türkçe** olmalıdır.
2. `summary_markdown`: Haftanın ana temalarını, öne çıkan ürün/UX/fiyatlama hamlelerini ve PM aksiyon önerilerini içeren kısa ve taranabilir Markdown metin olsun.
3. `highlights`: En önemli 3-6 içgörüyü seç. Her öğede yalnızca girdi verisindeki `company_slug`, `company_name`, `signal_type`, `impact_score` değerlerini kullan. Regülasyon içgörüleri için `company_slug: "regulatory"` ve `company_name: "Regülasyon Radarı"` kullan.
4. Yanıt formatı: SADECE aşağıdaki JSON şemasına uyan tek bir JSON objesi döndür.

Beklenen JSON Şeması:
{
  "title": "Haftalık Rekabet İstihbaratı Özeti (YYYY-MM-DD / YYYY-MM-DD)",
  "summary_markdown": "## Haftanın Özeti\\n...",
  "highlights": [
    {
      "company_slug": "midas",
      "company_name": "Midas",
      "headline": "Kısa öne çıkan başlık",
      "impact_score": 5,
      "signal_type": "feature_launch",
      "takeaway": "1 cümlelik yönetici çıkarımı"
    }
  ]
}"""


def _truncate(text: str, max_len: int = _MAX_ITEM_CONTENT_CHARS) -> str:
    cleaned = " ".join(str(text or "").split())
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[: max_len - 3].rstrip()}..."


def _format_metadata(meta: dict[str, Any]) -> str:
    if not meta:
        return "yok"
    important_keys = (
        "store",
        "app_name",
        "version",
        "rating",
        "rating_delta",
        "anomaly",
        "chart_rank",
        "page_type",
        "channel_name",
        "review_sentiment",
        "score",
    )
    parts: list[str] = []
    for key in important_keys:
        if key in meta and meta[key] not in (None, "", False):
            parts.append(f"{key}={meta[key]}")
    for key, val in meta.items():
        if key not in important_keys and val not in (None, "", False):
            parts.append(f"{key}={val}")
    return ", ".join(parts) if parts else "yok"


def is_anomaly_flagged(meta: dict[str, Any] | None) -> bool:
    """Return True when metadata signals a genuine store or soft-launch anomaly."""
    if not isinstance(meta, dict):
        return False
    anomaly = meta.get("anomaly")
    if isinstance(anomaly, bool):
        return anomaly
    if isinstance(anomaly, dict):
        return bool(anomaly.get("rating_drop_alert") or anomaly.get("silent_update"))
    return False


def _format_raw_item(item: dict[str, Any]) -> str:
    meta = dict(item.get("metadata") or {})
    item_id = str(item.get("id") or "")
    item_type = str(item.get("item_type") or "news")
    source_name = str(item.get("source_name") or "")
    title = _truncate(str(item.get("title") or ""), 200)
    content = _truncate(str(item.get("content") or ""), _MAX_ITEM_CONTENT_CHARS)
    published_at = str(item.get("published_at") or "")
    url = str(item.get("url") or "")
    meta_str = _format_metadata(meta)

    tag = ""
    if item_type == "store_review":
        rating = meta.get("rating")
        if isinstance(rating, (int, float)) and rating <= 3:
            tag = " [1-3★ ŞİKAYET]"
        elif isinstance(rating, (int, float)) and rating >= 4:
            tag = " [4-5★ ÖVGÜ]"
    elif is_anomaly_flagged(meta):
        tag = " [ANOMALİ TESPİT EDİLDİ]"

    return (
        f"- id: {item_id}\n"
        f"  item_type: {item_type}{tag} | source: {source_name} | published_at: {published_at}\n"
        f"  metadata: {meta_str}\n"
        f"  title: {title}\n"
        f"  content: {content}\n"
        f"  url: {url}"
    )


def _prioritize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Prioritize high-signal items (release notes, diffs, anomalies, 1-3★ reviews) within token budget."""

    def _priority(item: dict[str, Any]) -> tuple[int, str]:
        meta = item.get("metadata") or {}
        itype = item.get("item_type")
        if is_anomaly_flagged(meta):
            rank = 0
        elif itype in ("release_note", "page_diff", "regulatory"):
            rank = 1
        elif itype == "store_review":
            rating = meta.get("rating")
            rank = 2 if isinstance(rating, (int, float)) and rating <= 3 else 4
        elif itype in ("blog_post", "youtube_video"):
            rank = 3
        else:
            rank = 5
        return (rank, str(item.get("published_at") or ""))

    ordered = sorted(raw_items, key=_priority)
    return ordered[:_MAX_ITEMS_PER_BATCH]


def build_company_batch_prompt(
    company: dict[str, Any], raw_items: list[dict[str, Any]]
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) for synthesizing a single company's raw items."""
    selected = _prioritize_items(raw_items)
    grouped: dict[str, list[str]] = {
        "release_note": [],
        "page_diff": [],
        "store_review": [],
        "blog_post": [],
        "youtube_video": [],
        "news": [],
        "other": [],
    }
    for item in selected:
        itype = str(item.get("item_type") or "news")
        bucket = itype if itype in grouped else "other"
        grouped[bucket].append(_format_raw_item(item))

    section_titles = [
        ("release_note", "Sürüm Notları & Mağaza Anomalileri"),
        ("page_diff", "Web/Fiyat/Doküman Sayfası Değişiklikleri"),
        ("store_review", "Mağaza Kullanıcı Yorumları (1-3★ Şikayet & 4-5★ Övgü)"),
        ("blog_post", "Şirket Blog Yazıları"),
        ("youtube_video", "Resmî YouTube Kanal Duyuruları & Videolar"),
        ("news", "Haberler & Basın Yansımaları"),
        ("other", "Diğer Sinyaller"),
    ]

    sections: list[str] = []
    for key, label in section_titles:
        entries = grouped[key]
        if entries:
            sections.append(f"### {label} ({len(entries)})\n" + "\n".join(entries))

    company_header = (
        f"Şirket: {company.get('name')} (slug: {company.get('slug')})\n"
        f"Sektör: {company.get('sector')} | Bölge: {company.get('region')} | İş Modeli: {company.get('business_model')}\n"
        f"Toplam Ham Sinyal: {len(selected)} (toplam havuz: {len(raw_items)})\n"
    )

    user_prompt = (
        f"{company_header}\n"
        "Aşağıdaki ham sinyalleri incele. Birbiriyle ilişkili ürün değişikliklerini ve kullanıcı tepkilerini "
        "birleştirerek en fazla 3 adet yüksek kaliteli, tekil olmayan PM içgörüsü üret. "
        "Her içgörüde mutlaka `evidence_item_ids` alanına yukarıdaki öğelerin gerçek `id` UUID'lerini ekle.\n\n"
        + "\n\n".join(sections)
    )
    return _ANALYSIS_SYSTEM_PROMPT, user_prompt


def build_regulatory_prompt(
    raw_items: list[dict[str, Any]], tracked_companies: list[dict[str, Any]]
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) for cross-company BDDK/TCMB/SPK regulatory items."""
    selected = raw_items[:_MAX_ITEMS_PER_BATCH]
    fintech_companies = [
        c for c in tracked_companies if c.get("sector") == "fintech"
    ] or tracked_companies

    company_lines = [
        f"- {c.get('name')} (slug={c.get('slug')}, region={c.get('region')}, model={c.get('business_model')})"
        for c in fintech_companies
    ]
    item_lines = [_format_raw_item(item) for item in selected]

    user_prompt = (
        "Takip Edilen İlgili Şirketler:\n"
        + ("\n".join(company_lines) if company_lines else "- Türkiye Fintech Ekosistemi")
        + "\n\nDüzenleyici Kurum Ham Sinyalleri (BDDK / TCMB / SPK):\n"
        + "\n".join(item_lines)
        + "\n\nYukarıdaki regülasyon gelişmelerini özetle, ürün/uyumluluk etkisini açıkla ve "
        "`signal_type='regulatory'`, `target_metric='Trust/Compliance'` olacak şekilde en fazla 3 içgörü üret."
    )
    return _REGULATORY_SYSTEM_PROMPT, user_prompt


def build_sector_radar_prompt(
    sector: str,
    raw_items: list[dict[str, Any]],
    tracked_companies: list[dict[str, Any]],
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) for cross-company sector radar synthesis."""
    selected = _prioritize_items(raw_items)
    sector_companies = [
        c for c in tracked_companies if c.get("sector") == sector
    ] or tracked_companies

    company_lines = [
        f"- {c.get('name')} (slug={c.get('slug')}, region={c.get('region')}, model={c.get('business_model')})"
        for c in sector_companies
    ]
    item_lines = [_format_raw_item(item) for item in selected]

    sector_labels = {
        "fintech": "Fintech & Ödeme Sistemleri",
        "gaming": "Mobil Oyun & LiveOps",
        "mobile_apps": "Tüketici & AI Mobil Uygulamaları",
    }
    sector_label = sector_labels.get(sector, sector)

    user_prompt = (
        f"Sektör Radarı: {sector_label} (sector={sector})\n"
        f"Toplam Ham Sinyal: {len(selected)} (toplam havuz: {len(raw_items)})\n\n"
        "Takip Edilen Sektör Oyuncuları:\n"
        + ("\n".join(company_lines) if company_lines else f"- {sector_label} Ekosistemi")
        + "\n\nEkosistem, Platform, Sektör Yayını ve Topluluk Ham Sinyalleri:\n"
        + "\n".join(item_lines)
        + "\n\nYukarıdaki sektör sinyallerini tematik olarak gruplayıp en fazla 3 adet yüksek kaliteli, "
        "aksiyona dönük Türkçe PM içgörüsü üret. Her içgörüde mutlaka `evidence_item_ids` alanına "
        "yukarıdaki öğelerin gerçek `id` UUID'lerini ekle."
    )
    return _SECTOR_RADAR_SYSTEM_PROMPT, user_prompt


def build_weekly_digest_prompt(
    insights: list[dict[str, Any]], week_start: str, week_end: str
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) for generating an executive weekly PM digest."""
    compact_insights: list[dict[str, Any]] = []
    for ins in insights[:40]:
        sb = ins.get("sentiment_breakdown") or {}
        compact_insights.append(
            {
                "id": str(ins.get("id") or ""),
                "company_slug": ins.get("company_slug") or "regulatory",
                "company_name": ins.get("company_name") or "Regülasyon Radarı",
                "title": ins.get("title", ""),
                "signal_type": ins.get("signal_type", "market_move"),
                "target_metric": ins.get("target_metric", "Retention"),
                "impact_score": ins.get("impact_score", 3),
                "feature_summary": _truncate(str(ins.get("feature_summary") or ""), 300),
                "pm_takeaway": _truncate(str(ins.get("pm_takeaway") or ""), 300),
                "dominant_sentiment": sb.get("dominant_sentiment", "mixed"),
                "correlated_version": ins.get("correlated_version"),
                "rating_delta": ins.get("rating_delta"),
            }
        )

    user_prompt = (
        f"Dönem: {week_start} — {week_end}\n"
        f"Toplam İçgörü Sayısı: {len(compact_insights)}\n\n"
        "Aşağıdaki haftalık içgörüleri sentezleyerek Türkçe haftalık yönetici özeti ve öne çıkanlar listesi oluştur:\n"
        + json.dumps(compact_insights, ensure_ascii=False, indent=2)
    )
    return _DIGEST_SYSTEM_PROMPT, user_prompt


__all__ = [
    "build_company_batch_prompt",
    "build_regulatory_prompt",
    "build_sector_radar_prompt",
    "build_weekly_digest_prompt",
    "is_anomaly_flagged",
]
