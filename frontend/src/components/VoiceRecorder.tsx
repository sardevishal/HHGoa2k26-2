// VaaniRAG — Voice Recorder Component
import { Mic, MicOff, Square, X } from 'lucide-react';
import { Waveform } from './Waveform';

interface VoiceRecorderProps {
  recorderState: 'idle' | 'requesting' | 'recording' | 'stopped' | 'error';
  elapsedSeconds: number;
  errorMessage: string | null;
  onStart: () => void;
  onStop: () => void;
  onCancel: () => void;
  disabled?: boolean;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60).toString().padStart(2, '0');
  const s = (seconds % 60).toString().padStart(2, '0');
  return `${m}:${s}`;
}

export function VoiceRecorder({
  recorderState,
  elapsedSeconds,
  errorMessage,
  onStart,
  onStop,
  onCancel,
  disabled = false,
}: VoiceRecorderProps) {
  const isRecording = recorderState === 'recording';
  const isRequesting = recorderState === 'requesting';

  return (
    <div className="flex flex-col items-center gap-6">
      {/* Main mic button */}
      <div className="relative flex items-center justify-center">
        {isRecording && (
          <>
            <div className="pulse-ring" />
            <div className="pulse-ring-2" />
          </>
        )}

        <button
          id="mic-button"
          onClick={isRecording ? onStop : onStart}
          disabled={disabled || isRequesting}
          className="mic-btn mic-btn-large"
          aria-label={isRecording ? 'Stop recording' : 'Start recording'}
          style={{
            background: isRecording
              ? 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)'
              : 'var(--gradient-brand)',
            opacity: disabled || isRequesting ? 0.6 : 1,
          }}
        >
          {isRequesting ? (
            <div className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : isRecording ? (
            <Square size={32} className="text-white fill-white" />
          ) : (
            <Mic size={32} className="text-white" />
          )}
        </button>
      </div>

      {/* Status */}
      <div className="flex flex-col items-center gap-3">
        {isRecording && (
          <div className="flex flex-col items-center gap-2">
            <Waveform active={true} bars={14} />
            <div className="flex items-center gap-2">
              <div
                className="w-2 h-2 rounded-full bg-red-500"
                style={{ animation: 'pulse 1s infinite' }}
              />
              <span style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
                Listening • {formatTime(elapsedSeconds)}
              </span>
            </div>
          </div>
        )}

        {isRequesting && (
          <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
            Requesting microphone access...
          </p>
        )}

        {recorderState === 'idle' && !errorMessage && (
          <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
            Click to speak your question
          </p>
        )}
      </div>

      {/* Cancel button while recording */}
      {isRecording && (
        <button
          onClick={onCancel}
          style={{
            color: 'var(--text-muted)',
            fontSize: 13,
            display: 'flex',
            alignItems: 'center',
            gap: 4,
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            transition: 'color 0.2s',
          }}
          onMouseEnter={(e) => ((e.target as HTMLElement).style.color = 'var(--text-secondary)')}
          onMouseLeave={(e) => ((e.target as HTMLElement).style.color = 'var(--text-muted)')}
        >
          <X size={14} />
          Cancel
        </button>
      )}

      {/* Error state */}
      {recorderState === 'error' && errorMessage && (
        <div
          className="flex items-start gap-2 rounded-xl p-3"
          style={{
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            maxWidth: 360,
          }}
        >
          <MicOff size={16} style={{ color: '#ef4444', marginTop: 2, flexShrink: 0 }} />
          <p style={{ color: '#fca5a5', fontSize: 13, lineHeight: 1.5 }}>{errorMessage}</p>
        </div>
      )}
    </div>
  );
}
