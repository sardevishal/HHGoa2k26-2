// VaaniRAG — Performance Dashboard Page
import { useEffect, useState } from 'react';
import { fetchMetrics, fetchMetricsHistory } from '../services/api';
import type { MetricsSummary, QueryHistoryItem } from '../types';
import { TrendingUp, Clock, Database, Shield, RefreshCw, Activity } from 'lucide-react';

function StatCard({
  label,
  value,
  sub,
  color = 'var(--accent-primary)',
  icon,
}: {
  label: string;
  value: string | number;
  sub?: string;
  color?: string;
  icon: React.ReactNode;
}) {
  return (
    <div
      className="glass-card glass-card-hover"
      style={{ padding: '20px 24px' }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
        <div style={{ color }}>{icon}</div>
        <span style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 500 }}>{label}</span>
      </div>
      <div style={{ fontSize: 32, fontWeight: 800, color, fontFamily: 'monospace' }}>{value}</div>
      {sub && (
        <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>{sub}</p>
      )}
    </div>
  );
}

function LatencyRow({
  label,
  p50,
  p70,
  mean,
  maxVal,
}: {
  label: string;
  p50: number;
  p70: number;
  mean: number;
  maxVal: number;
}) {
  const barWidth = Math.min(100, (p50 / maxVal) * 100);
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: 13, color: 'var(--text-secondary)', fontWeight: 500 }}>{label}</span>
        <div style={{ display: 'flex', gap: 16 }}>
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            P50: <span style={{ color: '#10b981', fontWeight: 700 }}>{p50}ms</span>
          </span>
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            P70: <span style={{ color: '#f59e0b', fontWeight: 700 }}>{p70}ms</span>
          </span>
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            avg: <span style={{ color: 'var(--text-secondary)' }}>{mean}ms</span>
          </span>
        </div>
      </div>
      <div
        style={{
          height: 6,
          borderRadius: 4,
          background: 'rgba(148,163,184,0.1)',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            width: `${barWidth}%`,
            height: '100%',
            borderRadius: 4,
            background: 'var(--gradient-brand)',
            transition: 'width 0.8s ease',
          }}
        />
      </div>
    </div>
  );
}

export default function Performance() {
  const [metrics, setMetrics] = useState<MetricsSummary | null>(null);
  const [history, setHistory] = useState<QueryHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [m, h] = await Promise.all([fetchMetrics(), fetchMetricsHistory(50)]);
      setMetrics(m);
      setHistory(h.history.reverse());
    } catch (e) {
      setError('Could not load performance metrics. Make sure the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  return (
    <main
      style={{ minHeight: '100vh', paddingTop: 100, paddingBottom: 60 }}
    >
      <div className="bg-mesh" />
      <div
        style={{
          position: 'relative',
          zIndex: 1,
          maxWidth: 900,
          margin: '0 auto',
          padding: '0 20px',
        }}
      >
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 40 }}>
          <div>
            <h1
              style={{
                fontFamily: "'Space Grotesk', sans-serif",
                fontSize: 28,
                fontWeight: 800,
                marginBottom: 6,
              }}
              className="gradient-text"
            >
              Performance Dashboard
            </h1>
            <p style={{ fontSize: 14, color: 'var(--text-muted)' }}>
              Real latency metrics from actual pipeline executions. No fake numbers.
            </p>
          </div>
          <button
            id="refresh-metrics-button"
            onClick={loadData}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              padding: '10px 18px',
              background: 'rgba(99,102,241,0.1)',
              border: '1px solid rgba(99,102,241,0.3)',
              borderRadius: 10,
              color: 'var(--accent-primary)',
              fontSize: 13,
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <RefreshCw size={14} style={{ animation: loading ? 'spin 1s linear infinite' : 'none' }} />
            Refresh
          </button>
        </div>

        {error && (
          <div
            style={{
              background: 'rgba(239,68,68,0.08)',
              border: '1px solid rgba(239,68,68,0.3)',
              borderRadius: 12,
              padding: 20,
              marginBottom: 32,
              color: '#fca5a5',
              fontSize: 14,
            }}
          >
            {error}
          </div>
        )}

        {loading && !metrics && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
            <div style={{ display: 'flex', gap: 8 }}>
              {[0,1,2].map(i => (
                <div key={i} className="loading-dot" style={{ animationDelay: `${i*0.15}s` }} />
              ))}
            </div>
          </div>
        )}

        {metrics && (
          <>
            {/* Summary cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 16, marginBottom: 32 }}>
              <StatCard
                label="Total Queries"
                value={metrics.total_queries}
                sub="Since server start"
                icon={<Activity size={16} />}
                color="var(--accent-tertiary)"
              />
              <StatCard
                label="P50 Latency"
                value={metrics.total_ms ? `${metrics.total_ms.p50}ms` : 'N/A'}
                sub="Median end-to-end"
                icon={<Clock size={16} />}
                color="#10b981"
              />
              <StatCard
                label="P70 Latency"
                value={metrics.total_ms ? `${metrics.total_ms.p70}ms` : 'N/A'}
                sub="70th percentile"
                icon={<TrendingUp size={16} />}
                color="#f59e0b"
              />
              <StatCard
                label="P100 Latency"
                value={metrics.total_ms ? `${metrics.total_ms.p100}ms` : 'N/A'}
                sub="Worst case"
                icon={<Clock size={16} />}
                color="#ef4444"
              />
              <StatCard
                label="Avg Docs"
                value={metrics.avg_retrieved_docs ? metrics.avg_retrieved_docs.toFixed(1) : 'N/A'}
                sub="Per query retrieved"
                icon={<Database size={16} />}
                color="var(--accent-secondary)"
              />
              <StatCard
                label="Guardrail Rate"
                value={metrics.guardrail_rejection_rate !== undefined
                  ? `${(metrics.guardrail_rejection_rate * 100).toFixed(1)}%`
                  : 'N/A'}
                sub="Queries blocked"
                icon={<Shield size={16} />}
                color="#8b5cf6"
              />
            </div>

            {/* Latency breakdown */}
            {metrics.total_queries > 0 && (
              <div className="glass-card" style={{ padding: 28, marginBottom: 32 }}>
                <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 24, color: 'var(--text-primary)' }}>
                  Stage Latency Breakdown
                </h2>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                  {metrics.total_ms && (
                    <LatencyRow
                      label="Total Pipeline"
                      p50={metrics.total_ms.p50}
                      p70={metrics.total_ms.p70}
                      mean={metrics.total_ms.mean}
                      maxVal={metrics.total_ms.p100}
                    />
                  )}
                  {metrics.embedding_ms && (
                    <LatencyRow
                      label="Embedding"
                      p50={metrics.embedding_ms.p50}
                      p70={metrics.embedding_ms.p70}
                      mean={metrics.embedding_ms.mean}
                      maxVal={metrics.total_ms?.p100 || 1000}
                    />
                  )}
                  {metrics.retrieval_ms && (
                    <LatencyRow
                      label="Retrieval"
                      p50={metrics.retrieval_ms.p50}
                      p70={metrics.retrieval_ms.p70}
                      mean={metrics.retrieval_ms.mean}
                      maxVal={metrics.total_ms?.p100 || 1000}
                    />
                  )}
                  {metrics.generation_ms && (
                    <LatencyRow
                      label="Generation"
                      p50={metrics.generation_ms.p50}
                      p70={metrics.generation_ms.p70}
                      mean={metrics.generation_ms.mean}
                      maxVal={metrics.total_ms?.p100 || 1000}
                    />
                  )}
                </div>
              </div>
            )}

            {/* Query history table */}
            {history.length > 0 && (
              <div className="glass-card" style={{ padding: 28 }}>
                <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 20, color: 'var(--text-primary)' }}>
                  Recent Queries
                </h2>
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                        {['Query', 'Total', 'Embed', 'Retrieve', 'Generate', 'Grounded'].map(h => (
                          <th key={h} style={{ padding: '8px 12px', textAlign: 'left', fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {history.slice(0, 20).map((item) => (
                        <tr
                          key={item.request_id}
                          style={{ borderBottom: '1px solid rgba(148,163,184,0.05)' }}
                        >
                          <td style={{ padding: '10px 12px', fontSize: 13, color: 'var(--text-secondary)', maxWidth: 200 }}>
                            <span style={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                              {item.query}
                            </span>
                          </td>
                          <td style={{ padding: '10px 12px', fontSize: 13, fontFamily: 'monospace', color: item.total_ms < 200 ? '#10b981' : item.total_ms < 500 ? '#f59e0b' : '#ef4444' }}>
                            {item.total_ms.toFixed(0)}ms
                          </td>
                          <td style={{ padding: '10px 12px', fontSize: 13, fontFamily: 'monospace', color: 'var(--text-muted)' }}>
                            {item.embedding_ms.toFixed(0)}ms
                          </td>
                          <td style={{ padding: '10px 12px', fontSize: 13, fontFamily: 'monospace', color: 'var(--text-muted)' }}>
                            {item.retrieval_ms.toFixed(0)}ms
                          </td>
                          <td style={{ padding: '10px 12px', fontSize: 13, fontFamily: 'monospace', color: 'var(--text-muted)' }}>
                            {item.generation_ms.toFixed(0)}ms
                          </td>
                          <td style={{ padding: '10px 12px' }}>
                            <span style={{ fontSize: 11, color: item.grounded ? '#10b981' : '#ef4444', fontWeight: 700 }}>
                              {item.grounded ? '✓' : '✕'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {metrics.total_queries === 0 && (
              <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
                <Activity size={40} style={{ margin: '0 auto 16px', opacity: 0.3 }} />
                <p>No queries recorded yet. Ask some questions on the home page!</p>
              </div>
            )}
          </>
        )}
      </div>
    </main>
  );
}
