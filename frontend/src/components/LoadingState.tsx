// VaaniRAG — Loading State Component
import { Search, Brain, Zap } from 'lucide-react';

interface LoadingStateProps {
  phase: 'transcribing' | 'searching' | 'thinking';
}

const PHASES = {
  transcribing: {
    icon: <Zap size={20} />,
    title: 'Converting your voice to text...',
    subtitle: 'Using Sarvam AI Saarika v2',
    color: '#06b6d4',
  },
  searching: {
    icon: <Search size={20} />,
    title: 'Searching knowledge base...',
    subtitle: 'Hybrid retrieval across MSMARCO-XI passages',
    color: '#8b5cf6',
  },
  thinking: {
    icon: <Brain size={20} />,
    title: 'Preparing a grounded answer...',
    subtitle: 'Reranking & generating from retrieved context',
    color: '#6366f1',
  },
};

export function LoadingState({ phase }: LoadingStateProps) {
  const config = PHASES[phase];

  return (
    <div className="glass-card p-8 animate-fade-in-up flex flex-col items-center gap-5" style={{ maxWidth: 480 }}>
      {/* Icon with glow */}
      <div
        style={{
          width: 56,
          height: 56,
          borderRadius: '50%',
          background: `${config.color}20`,
          border: `1px solid ${config.color}40`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: config.color,
        }}
      >
        {config.icon}
      </div>

      {/* Text */}
      <div className="text-center">
        <p style={{ fontSize: 16, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 6 }}>
          {config.title}
        </p>
        <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>{config.subtitle}</p>
      </div>

      {/* Animated dots */}
      <div className="flex items-center gap-2">
        {[0, 1, 2, 3].map((i) => (
          <div
            key={i}
            className="loading-dot"
            style={{ animationDelay: `${i * 0.15}s`, background: config.color }}
          />
        ))}
      </div>

      {/* Pipeline steps visualization */}
      <div className="w-full mt-2">
        <div className="flex justify-between items-center gap-1">
          {['STT', 'Embed', 'Retrieve', 'Rerank', 'Generate'].map((step, i) => {
            const phaseIndex = { transcribing: 0, searching: 2, thinking: 4 }[phase];
            const isActive = i <= phaseIndex;
            return (
              <div key={step} className="flex flex-col items-center gap-1 flex-1">
                <div
                  style={{
                    height: 3,
                    borderRadius: 2,
                    background: isActive ? config.color : 'rgba(148, 163, 184, 0.1)',
                    transition: 'background 0.3s ease',
                  }}
                />
                <span
                  style={{
                    fontSize: 10,
                    color: isActive ? config.color : 'var(--text-muted)',
                    fontWeight: isActive ? 600 : 400,
                  }}
                >
                  {step}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
