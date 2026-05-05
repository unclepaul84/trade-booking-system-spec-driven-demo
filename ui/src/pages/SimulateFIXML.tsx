import React, { useState } from 'react';
import { Title, useNotify } from 'react-admin';
import { useNavigate } from 'react-router-dom';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

const today = new Date().toISOString().slice(0, 10);

const SAMPLE_FIXML = `<?xml version="1.0" encoding="UTF-8"?>
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="SIM-0001" LastQty="10" LastPx="12.50" TrdDt="${today}" ExecID="EXEC-SIM-0001">
    <Instrmt Sym="AAPL" Exch="XCBO" MMY="20261219" PutCall="1" StrkPx="200.0" SecTyp="OPT"/>
    <RptSide Side="1" Acct="ACCT-001"/>
    <RptSide Side="2" Acct="ACCT-003"/>
  </TrdCaptRpt>
</FIXML>`;

export const SimulateFIXML: React.FC = () => {
  const [xml, setXml] = useState(SAMPLE_FIXML);
  const [loading, setLoading] = useState(false);
  const [lastResult, setLastResult] = useState<{ message_id: string; topic: string } | null>(null);
  const notify = useNotify();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setLastResult(null);
    try {
      const res = await fetch(`${apiBase}/simulate/fixml`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ xml }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        notify(err.detail ?? 'Failed to publish message', { type: 'error' });
        return;
      }
      const data = await res.json();
      setLastResult(data);
      notify(`Published to Kafka topic "${data.topic}" (ID: ${data.message_id})`, { type: 'success' });
    } catch {
      notify('Network error', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: 24, maxWidth: 760 }}>
      <Title title="Simulate FIXML Inbound" />
      <h2 style={{ marginTop: 0 }}>Simulate FIXML Inbound</h2>
      <p style={{ color: '#6b7280', marginBottom: 20 }}>
        Paste or edit a FIXML Trade Capture Report and submit it to Kafka to simulate an inbound
        message. The consumer will pick it up and attempt to book a trade.
      </p>

      <form onSubmit={handleSubmit}>
        <label style={{ display: 'block', marginBottom: 8, fontWeight: 600 }}>
          FIXML Message
        </label>
        <textarea
          value={xml}
          onChange={(e) => setXml(e.target.value)}
          rows={16}
          style={{
            display: 'block',
            width: '100%',
            fontFamily: 'monospace',
            fontSize: '0.85rem',
            padding: '10px 12px',
            border: '1px solid #d1d5db',
            borderRadius: 4,
            resize: 'vertical',
            boxSizing: 'border-box',
          }}
          placeholder="Paste FIXML here…"
        />

        <div style={{ marginTop: 16, display: 'flex', gap: 12, alignItems: 'center' }}>
          <button
            type="submit"
            disabled={loading || !xml.trim()}
            style={{
              padding: '10px 24px',
              background: loading || !xml.trim() ? '#9ca3af' : '#3b82f6',
              color: '#fff',
              border: 'none',
              borderRadius: 4,
              cursor: loading || !xml.trim() ? 'not-allowed' : 'pointer',
              fontWeight: 600,
              fontSize: '1rem',
            }}
          >
            {loading ? 'Publishing…' : 'Publish to Kafka'}
          </button>

          <button
            type="button"
            onClick={() => setXml(SAMPLE_FIXML)}
            style={{
              padding: '10px 16px',
              background: 'transparent',
              color: '#3b82f6',
              border: '1px solid #3b82f6',
              borderRadius: 4,
              cursor: 'pointer',
              fontSize: '0.9rem',
            }}
          >
            Reset to sample
          </button>

          <button
            type="button"
            onClick={() => navigate('/raw-messages')}
            style={{
              padding: '10px 16px',
              background: 'transparent',
              color: '#6b7280',
              border: '1px solid #d1d5db',
              borderRadius: 4,
              cursor: 'pointer',
              fontSize: '0.9rem',
            }}
          >
            View Raw Messages →
          </button>
        </div>
      </form>

      {lastResult && (
        <div
          style={{
            marginTop: 24,
            padding: '14px 18px',
            background: '#ecfdf5',
            border: '1px solid #6ee7b7',
            borderRadius: 6,
            fontFamily: 'monospace',
            fontSize: '0.85rem',
          }}
        >
          <strong>Published successfully</strong>
          <br />
          Message ID: {lastResult.message_id}
          <br />
          Topic: {lastResult.topic}
        </div>
      )}
    </div>
  );
};
