import React, { useEffect, useState } from 'react';
import { Title } from 'react-admin';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

interface KafkaConfig {
  bootstrap_servers: string;
  topic: string;
  group_id: string;
  auto_offset_reset: string;
}

export const Settings: React.FC = () => {
  const [config, setConfig] = useState<KafkaConfig | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${apiBase}/config/kafka`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(setConfig)
      .catch((e) => setError(e.message));
  }, []);

  const rowStyle: React.CSSProperties = { marginBottom: 12 };
  const labelStyle: React.CSSProperties = { fontWeight: 600, display: 'block', marginBottom: 2, color: '#374151' };
  const valueStyle: React.CSSProperties = {
    display: 'block',
    padding: '8px 12px',
    background: '#f1f5f9',
    borderRadius: 4,
    fontFamily: 'monospace',
    color: '#1e293b',
  };

  return (
    <div style={{ padding: 24, maxWidth: 600 }}>
      <Title title="Settings" />
      <h2>Kafka Configuration</h2>
      {error && <p style={{ color: '#ef4444' }}>Error loading config: {error}</p>}
      {!config && !error && <p>Loading…</p>}
      {config && (
        <div>
          <div style={rowStyle}>
            <span style={labelStyle}>Bootstrap Servers</span>
            <span style={valueStyle}>{config.bootstrap_servers}</span>
          </div>
          <div style={rowStyle}>
            <span style={labelStyle}>Topic</span>
            <span style={valueStyle}>{config.topic}</span>
          </div>
          <div style={rowStyle}>
            <span style={labelStyle}>Consumer Group ID</span>
            <span style={valueStyle}>{config.group_id}</span>
          </div>
          <div style={rowStyle}>
            <span style={labelStyle}>Auto Offset Reset</span>
            <span style={valueStyle}>{config.auto_offset_reset}</span>
          </div>
        </div>
      )}
      <p style={{ color: '#6b7280', marginTop: 24, fontSize: '0.875rem' }}>
        Kafka settings are configured via environment variables and are read-only here.
      </p>
    </div>
  );
};

export default Settings;
