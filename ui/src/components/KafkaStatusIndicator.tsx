import React, { useEffect, useState } from 'react';

type KafkaStatus = 'connected' | 'reconnecting' | 'disconnected' | 'unknown';

interface StatusResponse {
  status: KafkaStatus;
  last_heartbeat: string | null;
  seconds_since_heartbeat: number | null;
}

const COLOR: Record<KafkaStatus, string> = {
  connected: '#22c55e',
  reconnecting: '#f59e0b',
  disconnected: '#ef4444',
  unknown: '#6b7280',
};

const LABEL: Record<KafkaStatus, string> = {
  connected: 'Kafka Connected',
  reconnecting: 'Kafka Reconnecting',
  disconnected: 'Kafka Disconnected',
  unknown: 'Kafka Unknown',
};

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

export const KafkaStatusIndicator: React.FC = () => {
  const [status, setStatus] = useState<KafkaStatus>('unknown');
  const [secondsAgo, setSecondsAgo] = useState<number | null>(null);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await fetch(`${apiBase}/kafka-status`);
        if (!res.ok) return;
        const data: StatusResponse = await res.json();
        setStatus(data.status ?? 'unknown');
        setSecondsAgo(data.seconds_since_heartbeat ?? null);
      } catch {
        setStatus('unknown');
      }
    };

    fetchStatus();
    const timer = setInterval(fetchStatus, 5000);
    return () => clearInterval(timer);
  }, []);

  const color = COLOR[status];
  const label = LABEL[status];
  const subtitle = secondsAgo !== null ? `Last heartbeat ${Math.round(secondsAgo)}s ago` : 'No heartbeat yet';

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <span
        style={{
          display: 'inline-block',
          width: 12,
          height: 12,
          borderRadius: '50%',
          background: color,
          flexShrink: 0,
        }}
      />
      <span style={{ fontWeight: 600, color }}>{label}</span>
      <span style={{ color: '#6b7280', fontSize: '0.85em' }}>({subtitle})</span>
    </div>
  );
};

export default KafkaStatusIndicator;
