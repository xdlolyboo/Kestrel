# Kestrel

**Kestrel** is an automated competitive intelligence platform built for Product Managers in **Fintech**, **Mobile Gaming**, and **Consumer/AI Mobile Apps** (Turkey & Global).

---

## Goal & Purpose

Product teams spend hours manually checking competitor app store updates, user reviews, pricing changes, industry news, and regulatory announcements. Kestrel automates this workflow end-to-end and turns raw market noise into structured, actionable PM insights:

- **Monitor competitors continuously** across App Store & Google Play (version updates, release notes, 1–5★ reviews, rating anomalies, top charts, soft launches), pricing/blog/API pages, official YouTube channels, industry RSS feeds, developer communities, and Turkish financial regulators (BDDK / TCMB / SPK).
- **Correlate product moves with user sentiment** by pairing competitor releases and pricing/feature changes directly with version-matched store reviews and rating shifts.
- **Deliver decision-ready PM takeaways** with signal classification (`feature_launch`, `ux_friction`, `monetization`, `pricing_change`, `regulatory`, `liveops`, `market_move`), target AARRR metric, impact scoring (1–5), verified evidence snippets, and weekly executive digests.

---

## Architecture Summary

Kestrel is structured as a lightweight, four-layer system:

| Layer | Technology | Responsibility |
| :--- | :--- | :--- |
| **Database** | **Supabase (PostgreSQL)** | Stores tracked companies, raw scraped signals, store/page snapshots, synthesized PM insights, weekly digests, and pipeline telemetry with Row Level Security (RLS). |
| **Collector & AI Worker** | **Python + GitHub Actions + OpenRouter** | Runs on a schedule to collect multi-source signals (`iTunes`, `Google Play`, `RSS`, `Jina Reader` page diffs, `YouTube Atom`, `Hacker News`, `BDDK/TCMB`), batches unprocessed items per company/sector, and synthesizes evidence-backed insights and weekly digests. |
| **REST API** | **FastAPI (FastAPI Cloud)** | Serves filtered feeds, KPI summaries, company snapshot timelines, insight evidence details, weekly digests, and pipeline health metrics with in-memory TTL caching and single-flight coalescing. |
| **Web Dashboard** | **React 19 + Vite + Tailwind CSS v4 (Vercel)** | Provides sector-scoped intelligence feeds (`Fintech`, `Mobile Gaming`, `Mobile Apps`), advanced filtering, competitor metric drawers, evidence inspection modals, weekly digest views, and pipeline health monitoring. |
