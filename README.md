# Kestrel — Rekabet İstihbaratı Platformu

Türkiye ve global **Fintech**, **Mobil Oyun** & **Mobil Uygulama** dikeylerindeki rakiplerin uygulama mağazası güncellemelerini, 1–5★ sürüm korelasyonlu kullanıcı yorumlarını, haber akışlarını, web/fiyatlandırma sayfası değişikliklerini, resmî YouTube kanal duyurularını ve regülasyon duyurularını otomatik toplayıp Product Manager odaklı aksiyon içgörülerine dönüştüren uçtan uca rekabet istihbaratı platformu.

---

## 1. Mimari Özet

Platform 5 ana katmandan oluşur:

1. **Veritabanı (`Supabase PostgreSQL`)**: Tüm şirket konfigürasyonları, ham sinyaller (`raw_items`), mağaza anlık görüntüleri (`store_snapshots`), sayfa diff kayıtları (`page_snapshots`), LLM içgörüleri (`insights`), haftalık özetler (`weekly_digests`) ve çalışma telemetrisi (`pipeline_runs`) Supabase üzerinde tutulur.
2. **Toplama & Sentez Worker (`worker/` + `GitHub Actions`)**:
   - Günde iki kez (`06:00` ve `18:00 UTC` — `.github/workflows/pipeline.yml`) çalışarak iTunes Lookup/Reviews, Google Play, Apple Top Charts, Google News/Sektör RSS, Jina Reader (`r.jina.ai` + SHA-256 diff), resmî YouTube Atom RSS (API anahtarsız) ve BDDK/TCMB regülasyon kaynaklarından veri toplar.
   - OpenRouter ücretsiz model zinciri (`gemini-2.5-flash:free` → `llama-3.3-70b-instruct:free` → `qwen3-32b:free` → `openrouter/free`) ve kota koruması (`MAX_LLM_REQUESTS_PER_RUN`) ile kanıt doğrulamalı (`evidence_item_ids`) Türkçe PM içgörüleri üretir.
   - Her Pazartesi (`05:00 UTC` — `.github/workflows/weekly_digest.yml`) haftalık özet oluşturup Slack/Discord webhook'larına iletir.
3. **REST API (`backend/` — `FastAPI`)**: Supabase verisini okuyan, kimlik bilgileri tanımlı olmadığında otomatik olarak deterministik mock veri setine (`backend/app/mock_data.py`) düşen `/api/*` uçlarını sunar.
4. **Web Arayüzü (`frontend/` — `React 19 + Vite + Tailwind CSS v4`)**: İçgörü akışı, gelişmiş filtreleme, şirket metrik çekmecesi (`CompanyDrawer`), haftalık özetler (`DigestsView`) ve pipeline sağlık ekranını (`PipelineHealthView`) içerir.
5. **Yayınlama (`Vercel` veya `FastAPI Cloud`)**: `vercel.json` ve `api/index.py` sayesinde frontend statik çıktısı (`frontend/dist`) ile FastAPI `/api/*` fonksiyonları tek bir Vercel projesinde servis edilebilir.

---

## 2. Klasör Yapısı

```text
pmApp/
├── api/
│   └── index.py                  # Vercel Serverless ASGI köprüsü (backend/app/main.py)
├── backend/
│   ├── app/
│   │   ├── config.py             # BackendSettings (Supabase & CORS ayarları)
│   │   ├── database.py           # Supabase + mock fallback repository katmanı
│   │   ├── main.py               # FastAPI uygulması ve 7 adet /api/* endpoint'i
│   │   ├── mock_data.py          # 16 şirket, 9 içgörü, 74 snapshot içeren mock veri
│   │   └── models.py             # Pydantic v2 yanıt şemaları
│   ├── tests/
│   │   └── test_api.py           # FastAPI & Vercel ASGI entegrasyon testleri
│   └── pyproject.toml            # Python >=3.11 bağımlılıkları & FastAPI entrypoint
├── docs/
│   └── contracts.md              # Paylaşılan DB şeması, enum ve REST API sözleşmesi
├── frontend/
│   ├── src/
│   │   ├── components/           # Header, StatsRibbon, FilterBar, InsightCard, Drawer vb.
│   │   ├── lib/                  # API istemcisi (api.ts) ve Türkçe etiketler (labels.ts)
│   │   ├── types/api.ts          # TypeScript API sözleşme tipleri
│   │   └── App.tsx               # Ana dashboard uygulaması
│   ├── package.json
│   └── vite.config.ts            # Lokal geliştirme için /api -> 127.0.0.1:8000 proxy
├── supabase/
│   └── migrations/
│       └── 001_init.sql          # 7 tablo, indeksler, trigger ve RLS politikaları
├── worker/
│   ├── scrapers/                 # store, charts, news_rss, page_diff, youtube, regulatory
│   ├── tests/
│   │   ├── test_sources_and_scrapers.py
│   │   └── test_analyzer_and_pipeline.py
│   ├── analyzer.py               # OpenRouterClient fallback zinciri + MockAnalyzer
│   ├── config.py                 # WorkerSettings (.env / ortam değişkenleri)
│   ├── db.py                     # Repository protokolü (SupabaseRepository + InMemoryRepository)
│   ├── digest.py                 # Haftalık özet üretimi ve Slack/Discord webhook gönderimi
│   ├── pipeline.py               # CLI orkestrasyonu (scrape -> analyze -> digest)
│   ├── prompts.py                # Türkçe PM analiz ve özet prompt şablonları
│   ├── pyproject.toml            # Python >=3.11 worker bağımlılıkları
│   ├── schemas.py                # LLM çıktı doğrulama şemaları
│   ├── sources.json              # 16 rakip, sektör RSS, regülasyon ve top chart tanımları
│   └── validate_sources.py       # sources.json Pydantic doğrulama ve --live kontrol CLI'ı
├── .github/workflows/
│   ├── pipeline.yml              # Günlük 06:00 & 18:00 UTC otomatik pipeline
│   └── weekly_digest.yml         # Haftalık Pazartesi 05:00 UTC digest workflow'u
├── .env.example                  # Örnek ortam değişkenleri
├── requirements.txt              # Vercel Python serverless bağımlılıkları
└── vercel.json                   # Tek projede Frontend + /api rewrite konfigürasyonu
```

---

## 3. Kurulum & Lokal Çalıştırma

### Önkoşullar
- **Python 3.11+** ve [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** ve `npm`

Ortam değişkenlerini hazırlamak için:

```bash
cp .env.example .env
```

> `.env` dosyası boş bırakılsa dahi Backend otomatik olarak **mock** modda, Worker ise `--dry-run` bayrağıyla tamamen bellekte çalışır. Supabase kurmadan gerçek scraping + OpenRouter AI çıktısını görmek için `.env` içine `OPENROUTER_API_KEY` ekleyip `make pipeline` (veya `worker/.venv/bin/python -m worker.pipeline`) çalıştırmanız yeterlidir; veriler `data/local_store.json` dosyasına yazılır ve Backend otomatik `local` moda geçer.

### Backend (`FastAPI`)

```bash
uv sync --project backend
# .venv içindeki dosyaların reload tetiklememesi için --reload-dir backend/app kullanın:
backend/.venv/bin/uvicorn app.main:app --app-dir backend --reload --reload-dir backend/app --port 8000
# veya kısaca:
make backend
# ya da:
backend/.venv/bin/python backend/run.py
```

Sağlık kontrolü:
```bash
curl http://127.0.0.1:8000/api/health
# {"status":"ok","data_source":"mock","version":"0.1.0"}
```

### Frontend (`React + Vite`)

```bash
cd frontend
npm install
npm run dev
```

Vite geliştirme sunucusu `http://localhost:5173` adresinde açılır ve `/api/*` isteklerini otomatik olarak `http://127.0.0.1:8000` adresindeki FastAPI sunucusuna yönlendirir.

### Worker

```bash
uv sync --project worker --extra dev
uv run --project worker python -m worker.validate_sources
```

Canlı kaynak erişilebilirliğini (iTunes Lookup & sektör RSS) test etmek için:

```bash
uv run --project worker python -m worker.validate_sources --live
```

---

## 4. Offline / Mock Test ve `--dry-run --skip-network` Kullanımı

Hiçbir veritabanı, API anahtarı veya harici ağ çağrısı gerektirmeden tüm pipeline ve API doğrulamasını çalıştırabilirsiniz:

### Offline Pipeline Çalıştırma

```bash
# Bellekte örnek veri üretimi + MockAnalyzer ile Türkçe içgörü sentezi
uv run --project worker python -m worker.pipeline --dry-run --skip-network

# Haftalık özet üretimi dahil uçtan uca offline çalıştırma
uv run --project worker python -m worker.pipeline --dry-run --skip-network --digest
```

Tek bir şirketi hedefli çalıştırmak veya sadece belirli bir aşamayı koşturmak için:

```bash
uv run --project worker python -m worker.pipeline --dry-run --skip-network --company midas
uv run --project worker python -m worker.pipeline --dry-run --scrape-only --skip-network
```

### Test Paketlerini Çalıştırma (`pytest`)

```bash
# Worker birim & entegrasyon testleri (tamamen offline, httpx.MockTransport kullanır)
uv run --project worker --extra dev pytest worker/tests

# Backend & Vercel ASGI entrypoint testleri
uv run --project backend --extra dev pytest backend/tests

# Frontend tip kontrolü ve production build testi
cd frontend && npm run build
```

---

## 5. Supabase `001_init.sql` Kurulumu & RLS Notu

1. [Supabase](https://supabase.com/) üzerinde yeni bir proje oluşturun.
2. **SQL Editor** ekranını açın ve [`supabase/migrations/001_init.sql`](supabase/migrations/001_init.sql) dosyasının tamamını çalıştırın.
3. Bu migration 7 tabloyu (`companies`, `raw_items`, `store_snapshots`, `page_snapshots`, `insights`, `weekly_digests`, `pipeline_runs`), performans indekslerini ve `companies.updated_at` trigger'ını oluşturur.

### Row Level Security (RLS) Notu

`001_init.sql` tüm 7 tabloda RLS'i aktif eder:
- **`anon` ve `authenticated` rolleri**: Yalnızca dashboard okuması için gereken 5 tabloda (`companies`, `insights`, `store_snapshots`, `weekly_digests`, `pipeline_runs`) `SELECT` yetkisine sahiptir. Ham kazıma verileri ve sayfa içeriklerini tutan `raw_items` ile `page_snapshots` tabloları dışarıya kapalıdır.
- **`service_role` rolü**: Tüm 7 tabloda okuma/yazma (`ALL`) yetkisine sahiptir. Worker (`SUPABASE_SERVICE_ROLE_KEY`) yazma işlemleri için bu anahtarı kullanmalıdır. Backend ise ister `SUPABASE_SERVICE_ROLE_KEY` ister `SUPABASE_ANON_KEY` ile okuma yapabilir.

---

## 6. `.env` ve GitHub Actions Secrets Tablosu

Aşağıdaki değişkenleri lokalde `.env` dosyasına, otomasyon için ise GitHub deposunda **Settings → Secrets and variables → Actions** altına ekleyin:

| Değişken / Secret | Zorunlu mu? | Kullanıldığı Yer | Açıklama |
| --- | --- | --- | --- |
| `SUPABASE_URL` | Prod için Evet | Worker, Backend | Supabase proje URL'i (`https://<ref>.supabase.co`). Boşsa mock/dry-run kullanılır. |
| `SUPABASE_ANON_KEY` | Opsiyonel | Backend | Public okuma anahtarı (RLS `SELECT` politikaları ile çalışır). |
| `SUPABASE_SERVICE_ROLE_KEY` | Worker için Evet | Worker, Backend | RLS bypass / yazma işlemleri için gizli service role anahtarı (asla frontend'e koymayın). |
| `OPENROUTER_API_KEY` | Canlı LLM için Evet | Worker | OpenRouter API anahtarı (`sk-or-v1-...`). Boşsa `MockAnalyzer` devreye girer. |
| `OPENROUTER_MODELS` | Hayır | Worker | Virgülle ayrılmış fallback model sırası. Varsayılan: `google/gemini-2.5-flash:free,meta-llama/llama-3.3-70b-instruct:free,qwen/qwen3-32b:free,openrouter/free`. |
| `MAX_LLM_REQUESTS_PER_RUN` | Hayır | Worker | Tek çalışma başına maksimum LLM çağrı kotası (varsayılan: `15`). |
| `JINA_API_KEY` | Hayır | Worker | Jina Reader (`r.jina.ai`) anahtarı. Anahtarsız **20 RPM**, ücretsiz key ile **500 RPM** + 10M token limiti sağlar. |
| `SLACK_WEBHOOK_URL` | Hayır | Worker (`--digest`) | Haftalık özetlerin gönderileceği Slack Incoming Webhook URL'i. |
| `DISCORD_WEBHOOK_URL` | Hayır | Worker (`--digest`) | Haftalık özetlerin gönderileceği Discord Webhook URL'i. |
| `REVIEW_LOOKBACK_DAYS` | Hayır | Worker | Mağaza yorumları geriye dönük tarama süresi (varsayılan: `7` gün). |
| `NEWS_LOOKBACK_HOURS` | Hayır | Worker | Haber tarama penceresi (varsayılan: `48` saat). |
| `YOUTUBE_LOOKBACK_DAYS` | Hayır | Worker | Resmî YouTube kanalı Atom RSS tarama süresi (varsayılan: `14` gün). |
| `RATING_DROP_THRESHOLD` | Hayır | Worker | Puan düşüş anomalisi eşiği (varsayılan: `-0.15`). |
| `CORS_ORIGINS` | Hayır | Backend | Virgülle ayrılmış izinli origin listesi (varsayılan: `http://localhost:5173`). |
| `VITE_API_BASE_URL` | Hayır | Frontend | API taban yolu. Tek Vercel projesinde `/api`, ayrı backend deploy'unda tam backend URL'i. |

### OpenRouter Ücretsiz Limit Notu (`50` vs `1.000` İstek/Gün)

- OpenRouter `:free` modellerinde yeni/bakiyesiz hesaplarda günlük limit **50 istek/gün** seviyesindedir (`MAX_LLM_REQUESTS_PER_RUN=15` ile günde 2 çalışma = 30 istek bu sınırın altında kalır).
- Hesaba toplamda en az **$10 lifetime top-up** yapıldığında `:free` modeller için günlük kota **1.000 istek/gün** seviyesine çıkar (kredi harcamadan ücretsiz modelleri daha rahat ölçekleyebilirsiniz).
- Kotanın aşılmasını önlemek için `OpenRouterClient` yalnızca `processed_at IS NULL` olan yeni ham verileri şirket bazında toplu (batch) işler ve `MAX_LLM_REQUESTS_PER_RUN` sınırına ulaştığında çalışmayı güvenli şekilde durdurur.

---

## 7. Deployment

### Seçenek A (Önerilen): Vercel (Frontend) + FastAPI Cloud (Backend) + Supabase (DB)

GitHub deposuna (`main` dalına) her `git push` yapıldığında hem frontend hem backend otomatik olarak güncellenir:

1. **Veritabanı (`Supabase`)**: `supabase/migrations/` altındaki SQL migration'ları uygulanmış durumdadır.
2. **Backend (`FastAPI Cloud` — `backend/`)**:
   - `backend/pyproject.toml` içinde `[tool.fastapi] entrypoint = "app.main:app"` hazırdır.
   - İlk deploy sonrası `.github/workflows/deploy-backend.yml` iş akışı `backend/**` değiştiğinde otomatik deploy yapar (`FASTAPI_CLOUD_TOKEN` & `FASTAPI_CLOUD_APP_ID` GitHub Secret'ları ile).
   - Ortam değişkenleri: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `CORS_ORIGINS`, `CORS_ORIGIN_REGEX`.
3. **Frontend (`Vercel` — `frontend/`)**:
   - Vercel projesinde **Root Directory**: `frontend` seçilir (`frontend/vercel.json` SPA yönlendirmesini ve güvenlik başlıklarını sağlar).
   - Ortam değişkeni: `VITE_API_BASE_URL=https://<fastapi-cloud-domain>/api`.
   - Vercel GitHub entegrasyonu ile her `main` push'u otomatik canlıya çıkar, her PR için otomatik önizleme (Preview) linki oluşur.
4. **Veri Pipeline & Haftalık Özetler (`GitHub Actions`)**:
   - `.github/workflows/pipeline.yml` günde iki kez veri çeker ve AI analizi üretir.
   - `.github/workflows/weekly_digest.yml` her Pazartesi 3 sektör + genel haftalık özetleri üretir.

### Seçenek B: Tek Vercel Projesinde Frontend + `/api`

Depo kökündeki [`vercel.json`](vercel.json), [`api/index.py`](api/index.py) ve [`requirements.txt`](requirements.txt) tek bir Vercel projesi için de hazırdır (**Root Directory**: `.`, `VITE_API_BASE_URL=/api`).
