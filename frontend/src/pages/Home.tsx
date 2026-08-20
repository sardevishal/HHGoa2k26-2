// VaaniRAG — Home Page
// Beautiful landing + voice interaction + results in one seamless flow
import { useState, useRef, useEffect } from 'react';
import { Mic, Send, Sparkles, Database, Shield, Zap } from 'lucide-react';
import { VoiceRecorder } from '../components/VoiceRecorder';
import { QueryPreview } from '../components/QueryPreview';
import { AnswerCard } from '../components/AnswerCard';
import { LoadingState } from '../components/LoadingState';
import { GuardrailMessage } from '../components/GuardrailMessage';
import { useVoiceRecorder } from '../hooks/useVoiceRecorder';
import { useRAGQuery } from '../hooks/useRAGQuery';
import type { STTResponse } from '../types';

const EXAMPLE_QUESTIONS = [
  'What is machine learning?',
  'How do vaccines work?',
  'What causes climate change?',
  'How does the immune system work?',
  'What is quantum computing?',
  'How is electricity generated?',
];

const FEATURES = [
  { icon: <Zap size={18} />, label: 'Fast', sub: 'Sub-200ms retrieval' },
  { icon: <Database size={18} />, label: 'Grounded', sub: 'MSMARCO-XI dataset' },
  { icon: <Shield size={18} />, label: 'Guardrailed', sub: 'Safe & honest' },
  { icon: <Sparkles size={18} />, label: 'Intelligent', sub: 'Hybrid RAG' },
];

export default function Home() {
  const [mode, setMode] = useState<'voice' | 'text'>('voice');
  const [textInput, setTextInput] = useState('');
  const [sttResult, setSttResult] = useState<STTResponse | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

  const {
    state: recorderState,
    audioBlob,
    elapsedSeconds,
    errorMessage: micError,
    startRecording,
    stopRecording,
    cancelRecording,
    reset: resetRecorder,
  } = useVoiceRecorder(60);

  const { appState, submitText, submitVoice, submitTranscript, reset: resetQuery } = useRAGQuery();

  // When audio is ready, send to STT
  useEffect(() => {
    if (audioBlob && recorderState === 'stopped') {
      submitVoice(audioBlob).then((result) => {
        if (result) setSttResult(result);
      });
    }
  }, [audioBlob, recorderState]);

  // Scroll to results when answer arrives
  useEffect(() => {
    if (appState.status === 'done' || appState.status === 'error') {
      setTimeout(() => {
        resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }, 100);
    }
  }, [appState.status]);

  const handleReset = () => {
    resetQuery();
    resetRecorder();
    setSttResult(null);
    setTextInput('');
  };

  const handleExampleClick = (q: string) => {
    setMode('text');
    setTextInput(q);
  };

  const handleTextSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (textInput.trim()) {
      submitText(textInput.trim());
    }
  };

  const showHero =
    appState.status === 'idle' ||
    appState.status === 'recording' ||
    recorderState === 'recording' ||
    recorderState === 'requesting';

  return (
    <main
      style={{
        minHeight: '100vh',
        paddingTop: 80,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
      }}
    >
      {/* Background mesh */}
      <div className="bg-mesh" />

      <div
        style={{
          position: 'relative',
          zIndex: 1,
          width: '100%',
          maxWidth: 720,
          padding: '0 20px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 48,
        }}
      >
        {/* ── Hero Section ──────────────────────────── */}
        {showHero && (
          <section className="flex flex-col items-center gap-8 text-center animate-fade-in-up" style={{ paddingTop: 48 }}>
            {/* Brand mark */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div
                style={{
                  width: 48,
                  height: 48,
                  borderRadius: 14,
                  background: 'var(--gradient-brand)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 0 40px rgba(99,102,241,0.4)',
                }}
              >
                <Mic size={24} className="text-white" />
              </div>
              <h1
                style={{
                  fontFamily: "'Space Grotesk', sans-serif",
                  fontSize: 36,
                  fontWeight: 800,
                  letterSpacing: '-1px',
                }}
                className="gradient-text"
              >
                VaaniRAG
              </h1>
            </div>

            <div>
              <p
                style={{
                  fontSize: 20,
                  fontWeight: 600,
                  color: 'var(--text-primary)',
                  marginBottom: 10,
                }}
              >
                Ask your knowledge base, naturally.
              </p>
              <p style={{ fontSize: 15, color: 'var(--text-muted)', maxWidth: 480, lineHeight: 1.6 }}>
                Speak your question and let AI retrieve grounded answers from the AI4Bharat MS MARCO-XI dataset.
              </p>
            </div>

            {/* Feature pills */}
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', justifyContent: 'center' }}>
              {FEATURES.map((f) => (
                <div
                  key={f.label}
                  className="glass-card"
                  style={{ padding: '10px 16px', borderRadius: 12, textAlign: 'center' }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: 'var(--accent-primary)' }}>
                    {f.icon}
                    <span style={{ fontWeight: 700, fontSize: 13, color: 'var(--text-primary)' }}>
                      {f.label}
                    </span>
                  </div>
                  <p style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>{f.sub}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* ── Mode Toggle ──────────────────────────── */}
        {appState.status === 'idle' && recorderState === 'idle' && (
          <div
            style={{
              display: 'flex',
              background: 'rgba(148,163,184,0.06)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 12,
              padding: 4,
              gap: 4,
            }}
          >
            {(['voice', 'text'] as const).map((m) => (
              <button
                key={m}
                id={`mode-${m}`}
                onClick={() => setMode(m)}
                style={{
                  padding: '8px 20px',
                  borderRadius: 9,
                  border: 'none',
                  cursor: 'pointer',
                  fontSize: 13,
                  fontWeight: 600,
                  transition: 'all 0.2s ease',
                  background: mode === m ? 'var(--gradient-brand)' : 'transparent',
                  color: mode === m ? 'white' : 'var(--text-muted)',
                }}
              >
                {m === 'voice' ? '🎙 Voice Mode' : '⌨ Text Mode'}
              </button>
            ))}
          </div>
        )}

        {/* ── Voice Mode ──────────────────────────── */}
        {mode === 'voice' &&
          (appState.status === 'idle' ||
            recorderState === 'recording' ||
            recorderState === 'requesting' ||
            recorderState === 'error') && (
            <div className="flex flex-col items-center gap-6">
              <VoiceRecorder
                recorderState={recorderState}
                elapsedSeconds={elapsedSeconds}
                errorMessage={micError}
                onStart={startRecording}
                onStop={stopRecording}
                onCancel={cancelRecording}
                disabled={appState.status !== 'idle'}
              />
            </div>
          )}

        {/* ── Text Mode ──────────────────────────── */}
        {mode === 'text' && appState.status === 'idle' && (
          <form onSubmit={handleTextSubmit} style={{ width: '100%' }}>
            <div
              className="glass-card"
              style={{ padding: '4px', borderRadius: 16, display: 'flex', gap: 8 }}
            >
              <input
                id="text-query-input"
                type="text"
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder="Ask anything from the knowledge base..."
                style={{
                  flex: 1,
                  background: 'transparent',
                  border: 'none',
                  outline: 'none',
                  padding: '14px 16px',
                  fontSize: 15,
                  color: 'var(--text-primary)',
                  fontFamily: 'Inter, sans-serif',
                }}
              />
              <button
                id="text-submit-button"
                type="submit"
                disabled={!textInput.trim()}
                style={{
                  background: textInput.trim() ? 'var(--gradient-brand)' : 'rgba(148,163,184,0.1)',
                  border: 'none',
                  borderRadius: 12,
                  padding: '0 20px',
                  color: textInput.trim() ? 'white' : 'var(--text-muted)',
                  cursor: textInput.trim() ? 'pointer' : 'default',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  fontSize: 14,
                  fontWeight: 600,
                  transition: 'all 0.2s ease',
                  margin: 4,
                }}
              >
                <Send size={16} />
                Ask
              </button>
            </div>
          </form>
        )}

        {/* ── Example Questions ──────────────────── */}
        {appState.status === 'idle' && (recorderState === 'idle' || recorderState === 'error') && (
          <div className="flex flex-col items-center gap-4" style={{ width: '100%' }}>
            <p style={{ fontSize: 12, color: 'var(--text-muted)', letterSpacing: '0.05em' }}>
              TRY ASKING
            </p>
            <div
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: 8,
                justifyContent: 'center',
              }}
            >
              {EXAMPLE_QUESTIONS.map((q) => (
                <button
                  key={q}
                  id={`example-${q.slice(0, 20).replace(/\s+/g, '-')}`}
                  onClick={() => handleExampleClick(q)}
                  style={{
                    background: 'var(--bg-glass)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: 20,
                    padding: '8px 16px',
                    fontSize: 13,
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                  }}
                  onMouseEnter={(e) => {
                    const el = e.currentTarget as HTMLButtonElement;
                    el.style.borderColor = 'rgba(99,102,241,0.4)';
                    el.style.color = 'var(--text-primary)';
                    el.style.background = 'rgba(99,102,241,0.08)';
                  }}
                  onMouseLeave={(e) => {
                    const el = e.currentTarget as HTMLButtonElement;
                    el.style.borderColor = 'var(--border-subtle)';
                    el.style.color = 'var(--text-secondary)';
                    el.style.background = 'var(--bg-glass)';
                  }}
                >
                  "{q}"
                </button>
              ))}
            </div>
          </div>
        )}

        {/* ── Transcript Preview ────────────────── */}
        {appState.status === 'transcript_ready' && (
          <QueryPreview
            transcript={appState.transcript}
            isMock={sttResult?.is_mock}
            onSubmit={(text) => submitTranscript(text)}
            onCancel={handleReset}
          />
        )}

        {/* ── Loading States ────────────────────── */}
        {appState.status === 'transcribing' && <LoadingState phase="transcribing" />}
        {appState.status === 'searching' && <LoadingState phase="searching" />}
        {appState.status === 'thinking' && <LoadingState phase="thinking" />}

        {/* ── Results ───────────────────────────── */}
        <div ref={resultsRef} style={{ width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16 }}>
          {appState.status === 'done' && (
            <>
              {appState.response.guardrail_triggered ? (
                <GuardrailMessage
                  message={appState.response.answer}
                  reason={appState.response.guardrail_reason}
                  onReset={handleReset}
                />
              ) : (
                <AnswerCard response={appState.response} />
              )}

              {/* Ask another question button */}
              <button
                id="ask-another-button"
                onClick={handleReset}
                style={{
                  background: 'none',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 10,
                  padding: '10px 22px',
                  color: 'var(--text-muted)',
                  fontSize: 13,
                  cursor: 'pointer',
                  marginBottom: 48,
                  transition: 'all 0.2s ease',
                }}
                onMouseEnter={(e) => {
                  const el = e.currentTarget as HTMLButtonElement;
                  el.style.color = 'var(--text-primary)';
                  el.style.borderColor = 'rgba(99,102,241,0.4)';
                }}
                onMouseLeave={(e) => {
                  const el = e.currentTarget as HTMLButtonElement;
                  el.style.color = 'var(--text-muted)';
                  el.style.borderColor = 'var(--border-subtle)';
                }}
              >
                ← Ask another question
              </button>
            </>
          )}

          {/* Error state */}
          {appState.status === 'error' && (
            <div className="animate-fade-in-up" style={{ maxWidth: 480, textAlign: 'center' }}>
              <div
                style={{
                  background: 'rgba(239,68,68,0.08)',
                  border: '1px solid rgba(239,68,68,0.3)',
                  borderRadius: 16,
                  padding: '24px',
                }}
              >
                <p style={{ fontSize: 15, color: '#fca5a5', marginBottom: 16 }}>
                  {appState.message}
                </p>
                <button
                  id="error-retry-button"
                  onClick={handleReset}
                  style={{
                    background: 'var(--gradient-brand)',
                    border: 'none',
                    borderRadius: 10,
                    padding: '10px 22px',
                    color: 'white',
                    fontSize: 14,
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  Try Again
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
