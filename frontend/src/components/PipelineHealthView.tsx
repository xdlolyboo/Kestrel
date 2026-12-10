import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { fetchPipelineHealth, peekPipelineHealthCache } from '../lib/api';
import {
  RUN_STATUS_LABELS,
  RUN_TYPE_LABELS,
  formatDateTime,
  formatDuration,
  getRunStatusBadgeClass,
} from '../lib/labels';
import type { DataSource, PipelineRunOut } from '../types/api';

interface PipelineHealthViewProps {
  onDataSource?: (source: DataSource) => void;
}

export function PipelineHealthView({ onDataSource }: PipelineHealthViewProps) {
  const [runs, setRuns] = useState<PipelineRunOut[]>(
    () => peekPipelineHealthCache(15)?.data.runs ?? [],
  );
  const [loading, setLoading] = useState(() => !peekPipelineHealthCache(15));
  const [error, setError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const loadRuns = useCallback(
    (signal?: AbortSignal, forceRefresh = false) => {
      const cached = !forceRefresh ? peekPipelineHealthCache(15) : null;
      if (cached) {
        setRuns(cached.data.runs);
        onDataSource?.(cached.data.data_source);
        setError(null);
        if (cached.isFresh) {
          setLoading(false);
          return;
        }
      } else {
        setLoading(true);
        setError(null);
      }

      fetchPipelineHealth(15, signal, forceRefresh)
        .then((res) => {
          setRuns(res.runs);
          onDataSource?.(res.data_source);
          setError(null);
        })
        .catch((err: unknown) => {
          if (err instanceof DOMException && err.name === 'AbortError') return;
          if (!cached) {
            setError(
              err instanceof Error
                ? err.message
                : 'Pipeline sağlık verileri alınamadı.',
            );
          }
        })
        .finally(() => {
          if (!signal?.aborted) {
            setLoading(false);
          }
        });
    },
    [onDataSource],
  );

  useEffect(() => {
    const controller = new AbortController();
    loadRuns(controller.signal, refreshKey > 0);
    return () => controller.abort();
  }, [loadRuns, refreshKey]);

  return (
    <div className="space-y-5">
      <div className="dot-grid-card flex flex-col gap-3 rounded-xl border border-[#242428] p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-bold text-[#FAFAFA]">
            Pipeline Sağlığı &amp; Çalışma Kayıtları
          </h2>
          <p className="mt-1 text-xs text-[#71717A]">
            Veri toplama, LLM analiz kotası, kaynak dağılımı ve hata kayıtları
          </p>
        </div>

        <button
          type="button"
          onClick={() => setRefreshKey((k) => k + 1)}
          disabled={loading}
          className="inline-flex w-fit items-center gap-1.5 rounded-lg border border-[#2A2A30] bg-[#111114] px-3 py-1.5 text-xs font-semibold text-[#B4B4BC] transition-colors hover:border-[#3A3A44] hover:text-[#FAFAFA] disabled:opacity-60"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`}
            aria-hidden="true"
          />
          <span>Yenile</span>
        </button>
      </div>

      {loading && runs.length === 0 && (
        <div className="h-64 animate-pulse rounded-xl border border-[#242428] bg-[#161618] p-5" />
      )}

      {error && !loading && (
        <div className="callout-rose flex items-start gap-3 rounded-xl border p-4 text-sm text-[#FAFAFA]">
          <AlertCircle
            className="mt-0.5 h-5 w-5 shrink-0 text-[#FB7185]"
            aria-hidden="true"
          />
          <div>
            <p className="font-semibold">Kayıtlar yüklenemedi</p>
            <p className="mt-0.5 text-xs text-[#B4B4BC]">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && runs.length === 0 && (
        <div className="rounded-xl border border-[#242428] bg-[#161618] p-10 text-center">
          <p className="text-sm font-medium text-[#B4B4BC]">
            Henüz kayıtlı pipeline çalışması bulunmuyor.
          </p>
        </div>
      )}

      {runs.length > 0 && (
        <>
          {/* Desktop Responsive Table */}
          <div className="hidden overflow-hidden rounded-xl border border-[#242428] bg-[#161618] md:block">
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#242428] bg-[#111114] text-[10.5px] font-bold tracking-[0.08em] text-[#71717A] uppercase">
                    <th scope="col" className="px-4 py-3">
                      Durum
                    </th>
                    <th scope="col" className="px-4 py-3">
                      İş Türü
                    </th>
                    <th scope="col" className="px-4 py-3">
                      Başlangıç / Süre
                    </th>
                    <th scope="col" className="px-4 py-3 text-right">
                      Çekilen
                    </th>
                    <th scope="col" className="px-4 py-3 text-right">
                      Eklenen
                    </th>
                    <th scope="col" className="px-4 py-3 text-right">
                      İçgörü
                    </th>
                    <th scope="col" className="px-4 py-3 text-right">
                      LLM İsteği
                    </th>
                    <th scope="col" className="px-4 py-3">
                      Kaynak Dağılımı &amp; Hatalar
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#202024]">
                  {runs.map((run) => (
                    <tr
                      key={run.id}
                      className="align-top transition-colors hover:bg-[#1C1C20]/60"
                    >
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getRunStatusBadgeClass(run.status)}`}
                        >
                          {RUN_STATUS_LABELS[run.status]}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 font-semibold whitespace-nowrap text-[#FAFAFA]">
                        {RUN_TYPE_LABELS[run.run_type] ?? run.run_type}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap text-[#B4B4BC] tabular-nums">
                        <div>{formatDateTime(run.started_at)}</div>
                        <div className="mt-0.5 text-[11px] text-[#71717A]">
                          {formatDuration(run.started_at, run.finished_at)}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono font-medium text-[#B4B4BC] tabular-nums">
                        {run.items_fetched}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono font-medium text-[#B4B4BC] tabular-nums">
                        {run.items_inserted}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono font-bold text-[#4ADE80] tabular-nums">
                        {run.insights_created}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono font-medium text-[#B4B4BC] tabular-nums">
                        {run.llm_requests_used}
                      </td>
                      <td className="px-4 py-3.5">
                        <SourceStatsPills stats={run.source_stats} />
                        <RunErrorsList errors={run.errors} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Mobile Card Fallback */}
          <div className="space-y-3 md:hidden">
            {runs.map((run) => (
              <article
                key={run.id}
                className="rounded-xl border border-[#242428] bg-[#161618] p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-bold text-[#FAFAFA]">
                    {RUN_TYPE_LABELS[run.run_type] ?? run.run_type}
                  </span>
                  <span
                    className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getRunStatusBadgeClass(run.status)}`}
                  >
                    {RUN_STATUS_LABELS[run.status]}
                  </span>
                </div>

                <div className="mt-1 flex items-center gap-2 text-xs text-[#71717A] tabular-nums">
                  <time dateTime={run.started_at}>
                    {formatDateTime(run.started_at)}
                  </time>
                  <span aria-hidden="true">·</span>
                  <span>{formatDuration(run.started_at, run.finished_at)}</span>
                </div>

                <div className="mt-3 grid grid-cols-4 gap-2 rounded-lg border border-[#242428] bg-[#111114] p-2.5 text-center text-xs tabular-nums">
                  <div>
                    <p className="text-[10px] text-[#71717A]">Çekilen</p>
                    <p className="font-mono font-bold text-[#FAFAFA]">
                      {run.items_fetched}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[#71717A]">Eklenen</p>
                    <p className="font-mono font-bold text-[#FAFAFA]">
                      {run.items_inserted}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[#71717A]">İçgörü</p>
                    <p className="font-mono font-bold text-[#4ADE80]">
                      {run.insights_created}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[#71717A]">LLM</p>
                    <p className="font-mono font-bold text-[#FAFAFA]">
                      {run.llm_requests_used}
                    </p>
                  </div>
                </div>

                <div className="mt-3 space-y-2">
                  <SourceStatsPills stats={run.source_stats} />
                  <RunErrorsList errors={run.errors} />
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function SourceStatsPills({ stats }: { stats: Record<string, number> }) {
  const entries = Object.entries(stats);
  if (entries.length === 0) {
    return <span className="text-[11px] text-[#71717A]">Kaynak detayı yok</span>;
  }

  return (
    <div className="flex flex-wrap gap-1.5">
      {entries.map(([source, count]) => (
        <span
          key={source}
          className="inline-flex items-center gap-1 rounded border border-[#242428] bg-[#111114] px-2 py-0.5 text-[11px] text-[#B4B4BC] tabular-nums"
        >
          <span className="font-semibold text-[#FAFAFA]">{source}:</span>
          <span className="font-mono">{count}</span>
        </span>
      ))}
    </div>
  );
}

function RunErrorsList({
  errors,
}: {
  errors: Array<string | Record<string, unknown>>;
}) {
  if (!errors || errors.length === 0) return null;

  return (
    <div className="callout-rose mt-2 rounded-lg border p-2.5 text-[11px] text-[#B4B4BC]">
      <p className="font-bold text-[#FB7185]">Hatalar ({errors.length}):</p>
      <ul className="mt-1 space-y-0.5">
        {errors.map((err, idx) => (
          <li key={idx} className="break-all">
            {typeof err === 'string' ? err : JSON.stringify(err)}
          </li>
        ))}
      </ul>
    </div>
  );
}
