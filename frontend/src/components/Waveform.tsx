// VaaniRAG — Waveform Animation Component
interface WaveformProps {
  active: boolean;
  bars?: number;
}

export function Waveform({ active, bars = 12 }: WaveformProps) {
  if (!active) return null;

  return (
    <div className="flex items-center justify-center gap-1" style={{ height: 32 }}>
      {Array.from({ length: bars }).map((_, i) => (
        <div
          key={i}
          className="waveform-bar"
          style={{
            animationDelay: `${(i * 0.08) % 0.8}s`,
            animationDuration: `${0.6 + (i % 4) * 0.15}s`,
            opacity: 0.7 + (i % 3) * 0.1,
          }}
        />
      ))}
    </div>
  );
}
