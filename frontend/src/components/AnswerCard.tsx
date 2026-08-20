// VaaniRAG — Answer Card Component
import { useState } from 'react';
import { Sparkles, BookOpen, ChevronDown, ChevronUp, Clock, Shield } from 'lucide-react';
import type { RAGResponse, SourceDocument } from '../types';

interface AnswerCardProps {
  response: RAGResponse;
}

function LatencyPill({ label, value }: { label: string; value: number }) {
  if (value <= 0) return null;
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 4,
        padding: '2px 8px',
        borderRadius: 6,
        background: 'rgba(99, 102, 241, 0.1)',
        border: '1px solid rgba(99, 102, 241, 0.2)',
        fontSize: 11,
        color: 'var(--text-muted)',
      }}
    >
      <span style={{ color: 'var(--accent-primary)', fontWeight: 600 }}>{value.toFixed(0)}ms</span>
      <span>{label}</span>
    </div>
  );
}

function SourceCard({ doc, index }: { doc: SourceDocument; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const scorePercent = Math.round(doc.score * 100);
  const scoreColor =
    doc.score >= 0.7 ? '#10b981' : doc.score >= 0.45 ? '#f59e0b' : '#ef4444';

  return (
    <div
      style={{
        border: '1px solid var(--border-subtle)',
        borderRadius: 12,
        overflow: 'hidden',
        transition: 'border-color 0.2s ease',
      }}
      onMouseEnter={(e) =>
        ((e.currentTarget as HTMLDivElement).style.borderColor = 'rgba(99,102,241,0.3)')
      }
      onMouseLeave={(e) =>
        ((e.currentTarget as HTMLDivElement).style.borderColor = 'var(--border-subtle)')
      }
    >
      <button
        id={`source-${index}-toggle`}
        onClick={() => setExpanded(!expanded)}
        style={{
          width: '100%',
          background: 'rgba(148, 163, 184, 0.04)',
          border: 'none',
          padding: '10px 14px',
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          textAlign: 'left',
        }}
      >
        <div
          style={{
            width: 6,
            height: 6,
            borderRadius: '50%',
            background: scoreColor,
            flexShrink: 0,
          }}
        />
        <span style={{ fontSize: 12, color: 'var(--text-secondary)', flex: 1, fontFamily: 'monospace' }}>
          {doc.doc_id}
        </span>
        <div
          style={{
            fontSize: 11,
            color: scoreColor,
            fontWeight: 600,
            background: `${scoreColor}15`,
            padding: '2px 6px',
            borderRadius: 4,
          }}
        >
          {scorePercent}%
        </div>
        {expanded ? (
          <ChevronUp size={14} style={{ color: 'var(--text-muted)' }} />
        ) : (
          <ChevronDown size={14} style={{ color: 'var(--text-muted)' }} />
        )}
      </button>

      {expanded && (
        <div
          style={{
            padding: '12px 14px',
            borderTop: '1px solid var(--border-subtle)',
            fontSize: 13,
            color: 'var(--text-secondary)',
            lineHeight: 1.7,
          }}
        >
          {doc.text}
          {doc.metadata?.original_query && (
            <div style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--border-subtle)' }}>
              <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                Original query: {String(doc.metadata.original_query)}
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function AnswerCard({ response }: AnswerCardProps) {
  const [showSources, setShowSources] = useState(false);
  const [showLatency, setShowLatency] = useState(false);

  const trustColor =
    response.trust_indicator.startsWith('✓')
      ? 'var(--success)'
      : response.trust_indicator.startsWith('⚠')
      ? 'var(--warning)'
      : 'var(--error)';

  const confidenceWidth = Math.round(response.confidence * 100);

  return (
    <div className="glass-card animate-fade-in-up" style={{ maxWidth: 640 }}>
      {/* Answer header */}
      <div
        style={{
          padding: '20px 24px 0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div
            style={{
              width: 28,
              height: 28,
              borderRadius: 8,
              background: 'var(--gradient-brand)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Sparkles size={14} className="text-white" />
          </div>
          <span style={{ fontWeight: 700, fontSize: 15, color: 'var(--text-primary)' }}>Answer</span>
        </div>

        {/* Trust indicator */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          <Shield size={13} style={{ color: trustColor }} />
          <span style={{ fontSize: 12, color: trustColor, fontWeight: 500 }}>
            {response.trust_indicator}
          </span>
        </div>
      </div>

      {/* Dev mode warning */}
      {response.is_dev_mode && (
        <div
          style={{
            margin: '12px 24px 0',
            padding: '8px 12px',
            background: 'rgba(245, 158, 11, 0.1)',
            border: '1px solid rgba(245, 158, 11, 0.3)',
            borderRadius: 8,
            fontSize: 12,
            color: '#fcd34d',
          }}
        >
          ⚠ DEV MODE — Configure GEMINI_API_KEY in .env for real AI answers
        </div>
      )}

      {/* Answer text */}
      <div style={{ padding: '16px 24px 0' }}>
        <p
          style={{
            fontSize: 15,
            lineHeight: 1.75,
            color: 'var(--text-primary)',
            whiteSpace: 'pre-wrap',
          }}
        >
          {response.answer}
        </p>
      </div>

      {/* Confidence bar */}
      <div style={{ padding: '16px 24px 0' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
          <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>Confidence</span>
          <span
            style={{
              fontSize: 12,
              fontWeight: 600,
              color:
                response.confidence_label === 'High'
                  ? 'var(--success)'
                  : response.confidence_label === 'Medium'
                  ? 'var(--warning)'
                  : 'var(--error)',
            }}
          >
            {response.confidence_label} ({confidenceWidth}%)
          </span>
        </div>
        <div
          style={{
            height: 4,
            borderRadius: 4,
            background: 'rgba(148, 163, 184, 0.12)',
            overflow: 'hidden',
          }}
        >
          <div className="confidence-bar-fill" style={{ width: `${confidenceWidth}%` }} />
        </div>
      </div>

      {/* Divider */}
      <div className="glow-line" style={{ margin: '20px 24px 0' }} />

      {/* Sources section */}
      {response.sources.length > 0 && (
        <div style={{ padding: '0 24px' }}>
          <button
            id="toggle-sources-button"
            onClick={() => setShowSources(!showSources)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              padding: '4px 0',
              color: 'var(--text-secondary)',
              fontSize: 13,
              fontWeight: 500,
            }}
          >
            <BookOpen size={14} />
            Sources ({response.retrieved_count} passages)
            {showSources ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>

          {showSources && (
            <div style={{ marginTop: 12, display: 'flex', flexDirection: 'column', gap: 8 }}>
              {response.sources.map((doc, i) => (
                <SourceCard key={doc.chunk_id} doc={doc} index={i} />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Latency breakdown */}
      <div style={{ padding: '12px 24px 20px' }}>
        <button
          id="toggle-latency-button"
          onClick={() => setShowLatency(!showLatency)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 6,
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            padding: '4px 0',
            color: 'var(--text-muted)',
            fontSize: 12,
          }}
        >
          <Clock size={12} />
          {response.latency.total_ms.toFixed(0)}ms total
          {showLatency ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        </button>

        {showLatency && (
          <div style={{ marginTop: 10, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            <LatencyPill label="STT" value={response.latency.stt_ms} />
            <LatencyPill label="Embed" value={response.latency.embedding_ms} />
            <LatencyPill label="Vector" value={response.latency.vector_retrieval_ms} />
            <LatencyPill label="BM25" value={response.latency.bm25_retrieval_ms} />
            <LatencyPill label="Fusion" value={response.latency.hybrid_fusion_ms} />
            <LatencyPill label="Rerank" value={response.latency.reranking_ms} />
            <LatencyPill label="Guard" value={response.latency.guardrail_ms} />
            <LatencyPill label="LLM" value={response.latency.generation_ms} />
          </div>
        )}
      </div>
    </div>
  );
}
