// VaaniRAG — Guardrail Message Component
import { AlertTriangle, XCircle, Info } from 'lucide-react';

interface GuardrailMessageProps {
  message: string;
  reason?: string;
  onReset: () => void;
}

export function GuardrailMessage({ message, reason, onReset }: GuardrailMessageProps) {
  const isLowRelevance = reason?.includes('relevance') || reason?.includes('retrieval');
  const isOffTopic = reason?.includes('topic') || reason?.includes('unsafe');

  const icon = isOffTopic ? (
    <XCircle size={20} style={{ color: '#ef4444' }} />
  ) : isLowRelevance ? (
    <AlertTriangle size={20} style={{ color: '#f59e0b' }} />
  ) : (
    <Info size={20} style={{ color: '#60a5fa' }} />
  );

  const borderColor = isOffTopic
    ? 'rgba(239, 68, 68, 0.3)'
    : isLowRelevance
    ? 'rgba(245, 158, 11, 0.3)'
    : 'rgba(96, 165, 250, 0.3)';

  const bgColor = isOffTopic
    ? 'rgba(239, 68, 68, 0.08)'
    : isLowRelevance
    ? 'rgba(245, 158, 11, 0.08)'
    : 'rgba(96, 165, 250, 0.08)';

  return (
    <div
      className="animate-fade-in-up"
      style={{
        maxWidth: 520,
        border: `1px solid ${borderColor}`,
        background: bgColor,
        borderRadius: 16,
        padding: '20px 24px',
      }}
    >
      <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
        <div style={{ marginTop: 2 }}>{icon}</div>
        <div style={{ flex: 1 }}>
          <p style={{ fontSize: 15, color: 'var(--text-primary)', lineHeight: 1.6 }}>{message}</p>
          {reason === 'low_relevance' && (
            <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 8 }}>
              Try rephrasing your question or ask about a different topic.
            </p>
          )}
        </div>
      </div>

      <button
        id="try-again-button"
        onClick={onReset}
        style={{
          marginTop: 16,
          background: 'rgba(148, 163, 184, 0.1)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 8,
          padding: '8px 16px',
          color: 'var(--text-secondary)',
          fontSize: 13,
          cursor: 'pointer',
          fontWeight: 500,
          transition: 'all 0.2s ease',
        }}
        onMouseEnter={(e) => {
          (e.currentTarget as HTMLButtonElement).style.background = 'rgba(148,163,184,0.18)';
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLButtonElement).style.background = 'rgba(148,163,184,0.1)';
        }}
      >
        Try a different question
      </button>
    </div>
  );
}
