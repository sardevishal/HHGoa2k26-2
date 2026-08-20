// VaaniRAG — RAG Query Hook
import { useState, useCallback } from 'react';
import { queryText, queryVoice, transcribeAudio } from '../services/api';
import type { RAGResponse, AppState, STTResponse } from '../types';

interface UseRAGQueryReturn {
  appState: AppState;
  submitText: (query: string) => Promise<void>;
  submitVoice: (audioBlob: Blob) => Promise<STTResponse | null>;
  submitTranscript: (transcript: string) => Promise<void>;
  reset: () => void;
}

export function useRAGQuery(): UseRAGQueryReturn {
  const [appState, setAppState] = useState<AppState>({ status: 'idle' });

  const reset = useCallback(() => {
    setAppState({ status: 'idle' });
  }, []);

  const submitText = useCallback(async (query: string) => {
    if (!query.trim()) return;
    setAppState({ status: 'searching' });
    try {
      setAppState({ status: 'thinking' });
      const response = await queryText(query.trim());
      setAppState({ status: 'done', response });
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Something went wrong. Please try again.';
      setAppState({ status: 'error', message });
    }
  }, []);

  const submitTranscript = useCallback(async (transcript: string) => {
    await submitText(transcript);
  }, [submitText]);

  const submitVoice = useCallback(async (audioBlob: Blob): Promise<STTResponse | null> => {
    try {
      // Step 1: Transcribe
      setAppState({ status: 'transcribing' });
      const sttResult = await transcribeAudio(audioBlob);
      
      if (!sttResult.transcript?.trim()) {
        setAppState({
          status: 'error',
          message: "I couldn't understand the audio. Please speak clearly and try again.",
        });
        return null;
      }

      // Step 2: Show transcript, let user confirm or edit
      setAppState({
        status: 'transcript_ready',
        transcript: sttResult.transcript,
      });

      return sttResult;
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Speech recognition failed. Please try again.";
      setAppState({ status: 'error', message });
      return null;
    }
  }, []);

  return { appState, submitText, submitVoice, submitTranscript, reset };
}
