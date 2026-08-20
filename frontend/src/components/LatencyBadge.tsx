// VaaniRAG — Latency Badge
interface LatencyBadgeProps {
  totalMs: number;
  className?: string;
}

export function LatencyBadge({ totalMs, className }: LatencyBadgeProps) {
  const color =
    totalMs < 200
      ? '#10b981'
      : totalMs < 500
      ? '#f59e0b'
      : '#ef4444';

  return (
    <div
      className={className}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 4,
        padding: '3px 10px',
        borderRadius: 20,
        background: `${color}18`,
        border: `1px solid ${color}40`,
        fontSize: 11,
        fontWeight: 600,
        color,
        fontFamily: 'monospace',
      }}
    >
      ⚡ {totalMs.toFixed(0)}ms
    </div>
  );
}
