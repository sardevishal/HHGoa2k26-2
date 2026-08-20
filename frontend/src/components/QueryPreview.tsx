// VaaniRAG — Query Preview (transcript editing)
import { useState, useEffect } from 'react';
import { Send, Edit3, CheckCircle } from 'lucide-react';

interface QueryPreviewProps {
  transcript: string;
  onSubmit: (text: string) => void;
  onCancel: () => void;
  isMock?: boolean;
}

export function QueryPreview({ transcript, onSubmit, onCancel, isMock }: QueryPreviewProps) {
  const [editedText, setEditedText] = useState(transcript);
  const [isEditing, setIsEditing] = useState(false);

  useEffect(() => {
    setEditedText(transcript);
  }, [transcript]);

  const handleSubmit = () => {
    if (editedText.trim()) {
      onSubmit(editedText.trim());
    }
  };

  return (
    <div className="glass-card p-6 animate-fade-in-up" style={{ maxWidth: 600 }}>
      {/* Header */}
      <div className="flex items-center gap-2 mb-4">
        <CheckCircle size={18} style={{ color: 'var(--success)' }} />
        <span style={{ color: 'var(--text-secondary)', fontSize: 13, fontWeight: 500 }}>
          I heard
        </span>
        {isMock && (
          <span
            style={{
              fontSize: 10,
              color: '#f59e0b',
              background: 'rgba(245, 158, 11, 0.15)',
              border: '1px solid rgba(245,158,11,0.3)',
              borderRadius: 4,
              padding: '1px 6px',
            }}
          >
            DEV MODE
          </span>
        )}
      </div>

      {/* Transcript display / edit */}
      {isEditing ? (
        <textarea
          id="transcript-edit"
          value={editedText}
          onChange={(e) => setEditedText(e.target.value)}
          autoFocus
          rows={3}
          style={{
            width: '100%',
            background: 'rgba(99, 102, 241, 0.08)',
            border: '1px solid rgba(99, 102, 241, 0.4)',
            borderRadius: 12,
            padding: '12px 14px',
            color: 'var(--text-primary)',
            fontSize: 16,
            fontFamily: 'Inter, sans-serif',
            resize: 'vertical',
            outline: 'none',
            lineHeight: 1.6,
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && e.metaKey) handleSubmit();
            if (e.key === 'Escape') setIsEditing(false);
          }}
        />
      ) : (
        <p
          style={{
            fontSize: 18,
            fontWeight: 500,
            color: 'var(--text-primary)',
            lineHeight: 1.5,
            padding: '8px 0',
          }}
        >
          "{editedText}"
        </p>
      )}

      {/* Actions */}
      <div className="flex items-center gap-3 mt-5">
        <button
          id="ask-button"
          onClick={handleSubmit}
          disabled={!editedText.trim()}
          style={{
            background: 'var(--gradient-brand)',
            color: 'white',
            border: 'none',
            borderRadius: 12,
            padding: '10px 24px',
            fontSize: 14,
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: 6,
            opacity: !editedText.trim() ? 0.5 : 1,
            transition: 'transform 0.2s ease, box-shadow 0.2s ease',
          }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLButtonElement).style.transform = 'scale(1.03)';
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLButtonElement).style.transform = 'scale(1)';
          }}
        >
          <Send size={14} />
          Ask
        </button>

        <button
          id="edit-transcript-button"
          onClick={() => setIsEditing(!isEditing)}
          style={{
            background: 'rgba(148, 163, 184, 0.08)',
            color: 'var(--text-secondary)',
            border: '1px solid var(--border-subtle)',
            borderRadius: 12,
            padding: '10px 18px',
            fontSize: 14,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: 6,
            transition: 'all 0.2s ease',
          }}
        >
          <Edit3 size={14} />
          {isEditing ? 'Done' : 'Edit'}
        </button>

        <button
          id="cancel-transcript-button"
          onClick={onCancel}
          style={{
            background: 'none',
            color: 'var(--text-muted)',
            border: 'none',
            padding: '10px 12px',
            fontSize: 14,
            cursor: 'pointer',
          }}
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
