// VaaniRAG — Voice Recorder Hook
// Handles MediaRecorder API, permission errors, and audio blob production.
import { useState, useRef, useCallback, useEffect } from 'react';

export type RecorderState = 'idle' | 'requesting' | 'recording' | 'stopped' | 'error';

interface UseVoiceRecorderReturn {
  state: RecorderState;
  audioBlob: Blob | null;
  elapsedSeconds: number;
  errorMessage: string | null;
  startRecording: () => Promise<void>;
  stopRecording: () => void;
  cancelRecording: () => void;
  reset: () => void;
}

export function useVoiceRecorder(maxSeconds: number = 60): UseVoiceRecorderReturn {
  const [state, setState] = useState<RecorderState>('idle');
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const startTimeRef = useRef<number>(0);

  const cleanup = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    mediaRecorderRef.current = null;
    chunksRef.current = [];
  }, []);

  const startRecording = useCallback(async () => {
    try {
      setState('requesting');
      setErrorMessage(null);
      setAudioBlob(null);
      setElapsedSeconds(0);
      chunksRef.current = [];

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 16000,
        },
      });
      streamRef.current = stream;

      // Pick best supported MIME type
      const mimeType = [
        'audio/webm;codecs=opus',
        'audio/webm',
        'audio/ogg;codecs=opus',
        'audio/ogg',
        'audio/mp4',
      ].find((m) => MediaRecorder.isTypeSupported(m)) || '';

      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, {
          type: mimeType || 'audio/webm',
        });
        setAudioBlob(blob);
        setState('stopped');
        cleanup();
      };

      recorder.onerror = () => {
        setErrorMessage('Recording failed. Please try again.');
        setState('error');
        cleanup();
      };

      recorder.start(100); // collect data every 100ms
      startTimeRef.current = Date.now();
      setState('recording');

      // Timer
      timerRef.current = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startTimeRef.current) / 1000);
        setElapsedSeconds(elapsed);
        if (elapsed >= maxSeconds) {
          recorder.stop();
        }
      }, 1000);
    } catch (err: unknown) {
      cleanup();
      const error = err as Error;
      if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
        setErrorMessage(
          'Microphone access is required to use voice search. Please allow microphone access in your browser settings.'
        );
      } else if (error.name === 'NotFoundError') {
        setErrorMessage('No microphone found. Please connect a microphone and try again.');
      } else {
        setErrorMessage('Could not access microphone. Please try again.');
      }
      setState('error');
    }
  }, [cleanup, maxSeconds]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && state === 'recording') {
      mediaRecorderRef.current.stop();
    }
  }, [state]);

  const cancelRecording = useCallback(() => {
    if (mediaRecorderRef.current && state === 'recording') {
      mediaRecorderRef.current.onstop = null; // Prevent blob from being set
      mediaRecorderRef.current.stop();
    }
    cleanup();
    setState('idle');
    setAudioBlob(null);
    setElapsedSeconds(0);
  }, [state, cleanup]);

  const reset = useCallback(() => {
    cleanup();
    setState('idle');
    setAudioBlob(null);
    setElapsedSeconds(0);
    setErrorMessage(null);
  }, [cleanup]);

  // Cleanup on unmount
  useEffect(() => () => cleanup(), [cleanup]);

  return {
    state,
    audioBlob,
    elapsedSeconds,
    errorMessage,
    startRecording,
    stopRecording,
    cancelRecording,
    reset,
  };
}
