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
    <div className="space-y-6">
      <header className="flex flex-col gap-3 border-b-2 border-[#141413] pb-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="section-rule-heading editorial-kicker text-[#B91C1C]">
            Veri Toplama &amp; Operasyon Kayıtları
          </p>
          <h1 className="mt-1 font-display text-2xl font-extrabold tracking-[-0.025em] text-[#141413] sm:text-[28px]">
            Pipeline Sağlığı &amp; Çalışma Günlüğü
          </h1>
          <p className="mt-1 text-sm text-[#5C5851]">
            Otomatik veri tarama koşuları, LLM analiz kotası, kaynak dağılımı ve hata kayıtları
          </p>
        </div>

        <button
          type="button"
          onClick={() => setRefreshKey((k) => k + 1)}
          disabled={loading}
          className="inline-flex w-fit items-center gap-1.5 rounded-[3px] border border-[#141413] bg-white px-3.5 py-2 text-xs font-bold text-[#141413] transition-colors hover:bg-[#141413] hover:text-[#FAF8F4] disabled:opacity-60"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`}
            aria-hidden="true"
          />
          <span>Yenile</span>
        </button>
      </header>

      {loading && runs.length === 0 && (
        <div className="h-64 animate-pulse rounded-[4px] border border-[#E4DFD4] bg-white p-5" />
      )}

      {error && !loading && (
        <div className="takeaway-note-crimson flex items-start gap-3 rounded-[4px] p-4 text-sm text-[#141413]">
          <AlertCircle
            className="mt-0.5 h-5 w-5 shrink-0 text-[#B91C1C]"
            aria-hidden="true"
          />
          <div>
            <p className="font-bold">Kayıtlar yüklenemedi</p>
            <p className="mt-0.5 text-xs text-[#5C5851]">{error}</p>
          </div>
        </div>
      )}

      {!loading && !error && runs.length === 0 && (
        <div className="rounded-[4px] border border-[#E4DFD4] bg-white p-10 text-center">
          <p className="text-sm font-medium text-[#5C5851]">
            Henüz kayıtlı pipeline çalışması bulunmuyor.
          </p>
        </div>
      )}

      {runs.length > 0 && (
        <>
          {/* Desktop Ledger Table */}
          <div className="hidden overflow-hidden rounded-[4px] border border-[#DFD9CC] bg-white md:block">
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#CFC8BA] bg-[#FAF8F4] text-[10.5px] font-bold tracking-[0.08em] text-[#5C5851] uppercase">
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
                <tbody className="divide-y divide-[#ECE7DD]">
                  {runs.map((run) => (
                    <tr
                      key={run.id}
                      className="align-top transition-colors hover:bg-[#FAF8F4]"
                    >
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 text-[10.5px] font-bold uppercase ${getRunStatusBadgeClass(run.status)}`}
                        >
                          {RUN_STATUS_LABELS[run.status]}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 font-bold whitespace-nowrap text-[#141413]">
                        {RUN_TYPE_LABELS[run.run_type] ?? run.run_type}
                      </td>
                      <td className="px-4 py-3.5 font-mono-tabular whitespace-nowrap text-[#3A3833]">
                        <div>{formatDateTime(run.started_at)}</div>
                        <div className="mt-0.5 text-[11px] text-[#78736A]">
                          {formatDuration(run.started_at, run.finished_at)}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono-tabular font-medium text-[#3A3833]">
                        {run.items_fetched}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono-tabular font-medium text-[#3A3833]">
                        {run.items_inserted}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono-tabular font-bold text-[#065F46]">
                        {run.insights_created}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono-tabular font-medium text-[#3A3833]">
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
                className="rounded-[4px] border border-[#DFD9CC] bg-white p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-display text-sm font-bold text-[#141413]">
                    {RUN_TYPE_LABELS[run.run_type] ?? run.run_type}
                  </span>
                  <span
                    className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 text-[10.5px] font-bold uppercase ${getRunStatusBadgeClass(run.status)}`}
                  >
                    {RUN_STATUS_LABELS[run.status]}
                  </span>
                </div>

                <div className="mt-1 flex items-center gap-2 font-mono-tabular text-xs text-[#78736A]">
                  <time dateTime={run.started_at}>
                    {formatDateTime(run.started_at)}
                  </time>
                  <span aria-hidden="true">·</span>
                  <span>{formatDuration(run.started_at, run.finished_at)}</span>
                </div>

                <div className="mt-3 grid grid-cols-4 gap-px overflow-hidden rounded-[2px] border border-[#E4DFD4] bg-[#E4DFD4] text-center text-xs">
                  <div className="bg-[#FAF8F4] p-2">
                    <p className="text-[10px] text-[#78736A]">Çekilen</p>
                    <p className="font-mono-tabular font-bold text-[#141413]">
                      {run.items_fetched}
                    </p>
                  </div>
                  <div className="bg-[#FAF8F4] p-2">
                    <p className="text-[10px] text-[#78736A]">Eklenen</p>
                    <p className="font-mono-tabular font-bold text-[#141413]">
                      {run.items_inserted}
                    </p>
                  </div>
                  <div className="bg-[#FAF8F4] p-2">
                    <p className="text-[10px] text-[#78736A]">İçgörü</p>
                    <p className="font-mono-tabular font-bold text-[#065F46]">
                      {run.insights_created}
                    </p>
                  </div>
                  <div className="bg-[#FAF8F4] p-2">
                    <p className="text-[10px] text-[#78736A]">LLM</p>
                    <p className="font-mono-tabular font-bold text-[#141413]">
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
    return <span className="text-[11px] text-[#78736A]">Kaynak detayı yok</span>;
  }

  return (
    <div className="flex flex-wrap gap-1.5">
      {entries.map(([source, count]) => (
        <span
          key={source}
          className="inline-flex items-center gap-1 rounded-[2px] border border-[#E4DFD4] bg-[#FAF8F4] px-2 py-0.5 text-[11px] text-[#5C5851]"
        >
          <span className="font-semibold text-[#141413]">{source}:</span>
          <span className="font-mono-tabular">{count}</span>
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
    <div className="takeaway-note-crimson mt-2 rounded-[3px] p-2.5 text-[11px] text-[#3A3833]">
      <p className="font-bold text-[#991B1B]">Hatalar ({errors.length}):</p>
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
