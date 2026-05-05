import React, { useState } from 'react';
import { useNotify } from 'react-admin';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

interface WhatIfTradeResult {
  trade_id: string;
  matched: boolean;
  action: string | null;
  context: Record<string, unknown>;
}

interface WhatIfTradesResponse {
  rule_id: string;
  results: WhatIfTradeResult[];
}

interface WhatIfFIXMLResponse {
  rule_id: string;
  matched: boolean;
  action: string | null;
  context: Record<string, unknown>;
}

interface WhatIfPanelProps {
  ruleId: string;
}

const TAB_STYLE = (active: boolean): React.CSSProperties => ({
  padding: '8px 16px',
  border: 'none',
  borderBottom: active ? '2px solid #3b82f6' : '2px solid transparent',
  background: 'none',
  cursor: 'pointer',
  fontWeight: active ? 600 : 400,
  color: active ? '#3b82f6' : '#6b7280',
  fontSize: '0.9rem',
});

const MATCH_CHIP = (matched: boolean): React.CSSProperties => ({
  display: 'inline-block',
  padding: '2px 8px',
  borderRadius: 10,
  fontSize: '0.8rem',
  background: matched ? '#dcfce7' : '#f3f4f6',
  color: matched ? '#16a34a' : '#6b7280',
  fontWeight: 600,
});

function shortId(id: string): string {
  return id.slice(0, 8) + '…';
}

// --- Existing Trades Tab -------------------------------------------------------

const ExistingTradesTab: React.FC<{ ruleId: string }> = ({ ruleId }) => {
  const [results, setResults] = useState<WhatIfTradeResult[] | null>(null);
  const [loading, setLoading] = useState(false);
  const notify = useNotify();

  const runWhatIf = async () => {
    setLoading(true);
    try {
      const res = await fetch(
        `${apiBase}/auto-action-rules/${ruleId}/what-if/trades?limit=50`,
        { method: 'POST' }
      );
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        notify(err.detail ?? 'What-if failed', { type: 'error' });
        return;
      }
      const data: WhatIfTradesResponse = await res.json();
      setResults(data.results);
    } catch {
      notify('Network error', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const matchedCount = results?.filter((r) => r.matched).length ?? 0;

  return (
    <div>
      <div style={{ marginBottom: 12 }}>
        <button
          onClick={runWhatIf}
          disabled={loading}
          style={{
            padding: '8px 16px',
            background: '#3b82f6',
            color: '#fff',
            border: 'none',
            borderRadius: 4,
            cursor: loading ? 'not-allowed' : 'pointer',
            fontWeight: 600,
          }}
        >
          {loading ? 'Running…' : 'Run What-If'}
        </button>
        {results !== null && (
          <span style={{ marginLeft: 12, color: '#6b7280', fontSize: '0.9rem' }}>
            {matchedCount} / {results.length} trades matched
          </span>
        )}
      </div>

      {results !== null && results.length === 0 && (
        <p style={{ color: '#6b7280', fontStyle: 'italic' }}>
          No PENDING_BOOKING trades found.
        </p>
      )}

      {results !== null && results.length > 0 && (
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ background: '#f9fafb', borderBottom: '1px solid #e5e7eb' }}>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Trade ID</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Matched</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Side</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Qty</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Underlying</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Type</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Strike</th>
              </tr>
            </thead>
            <tbody>
              {results.map((r) => (
                <tr
                  key={r.trade_id}
                  style={{ borderBottom: '1px solid #f3f4f6', background: r.matched ? '#f0fdf4' : undefined }}
                >
                  <td style={{ padding: '6px 10px', fontFamily: 'monospace' }}>{shortId(r.trade_id)}</td>
                  <td style={{ padding: '6px 10px' }}>
                    <span style={MATCH_CHIP(r.matched)}>{r.matched ? '✓ Match' : '–'}</span>
                  </td>
                  <td style={{ padding: '6px 10px' }}>{String(r.context.side ?? '–')}</td>
                  <td style={{ padding: '6px 10px' }}>{String(r.context.quantity ?? '–')}</td>
                  <td style={{ padding: '6px 10px' }}>{String(r.context.underlying ?? '–')}</td>
                  <td style={{ padding: '6px 10px' }}>{String(r.context.option_type ?? '–')}</td>
                  <td style={{ padding: '6px 10px' }}>{r.context.strike != null ? String(r.context.strike) : '–'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

// --- FIXML Tab ---------------------------------------------------------------

const FIXMLTab: React.FC<{ ruleId: string }> = ({ ruleId }) => {
  const [fixml, setFixml] = useState('');
  const [result, setResult] = useState<WhatIfFIXMLResponse | null>(null);
  const [parseError, setParseError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const notify = useNotify();

  const runWhatIf = async () => {
    if (!fixml.trim()) {
      notify('Please enter FIXML XML', { type: 'warning' });
      return;
    }
    setLoading(true);
    setParseError(null);
    setResult(null);
    try {
      const res = await fetch(
        `${apiBase}/auto-action-rules/${ruleId}/what-if/fixml`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ fixml_xml: fixml }),
        }
      );
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        setParseError(err.detail ?? 'Request failed');
        return;
      }
      const data: WhatIfFIXMLResponse = await res.json();
      setResult(data);
    } catch {
      notify('Network error', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <textarea
        value={fixml}
        onChange={(e) => setFixml(e.target.value)}
        placeholder="Paste FIXML XML here…"
        rows={8}
        style={{
          width: '100%',
          fontFamily: 'monospace',
          fontSize: '0.8rem',
          padding: 8,
          border: '1px solid #d1d5db',
          borderRadius: 4,
          boxSizing: 'border-box',
          resize: 'vertical',
        }}
      />
      <div style={{ marginTop: 8, marginBottom: 12 }}>
        <button
          onClick={runWhatIf}
          disabled={loading}
          style={{
            padding: '8px 16px',
            background: '#3b82f6',
            color: '#fff',
            border: 'none',
            borderRadius: 4,
            cursor: loading ? 'not-allowed' : 'pointer',
            fontWeight: 600,
          }}
        >
          {loading ? 'Running…' : 'Run What-If'}
        </button>
      </div>

      {parseError && (
        <div style={{ color: '#ef4444', background: '#fef2f2', padding: 10, borderRadius: 4, marginBottom: 10 }}>
          {parseError}
        </div>
      )}

      {result !== null && (
        <div>
          <div style={{ marginBottom: 10 }}>
            <span style={MATCH_CHIP(result.matched)}>
              {result.matched ? `✓ Would ${result.action}` : '– No match'}
            </span>
          </div>
          <table style={{ borderCollapse: 'collapse', fontSize: '0.85rem', width: '100%' }}>
            <thead>
              <tr style={{ background: '#f9fafb', borderBottom: '1px solid #e5e7eb' }}>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Field</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>Value</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(result.context).map(([k, v]) => (
                <tr key={k} style={{ borderBottom: '1px solid #f3f4f6' }}>
                  <td style={{ padding: '6px 10px', fontWeight: 600, color: '#4b5563' }}>{k}</td>
                  <td style={{ padding: '6px 10px', fontFamily: 'monospace' }}>
                    {v == null ? <span style={{ color: '#9ca3af' }}>null</span> : String(v)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

// --- Main Component -----------------------------------------------------------

export const WhatIfPanel: React.FC<WhatIfPanelProps> = ({ ruleId }) => {
  const [activeTab, setActiveTab] = useState<'trades' | 'fixml'>('trades');

  return (
    <div
      style={{
        marginTop: 24,
        border: '1px solid #e5e7eb',
        borderRadius: 8,
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          background: '#f9fafb',
          padding: '12px 16px 0',
          borderBottom: '1px solid #e5e7eb',
          display: 'flex',
          alignItems: 'center',
          gap: 0,
        }}
      >
        <span style={{ fontWeight: 600, marginRight: 16, fontSize: '0.9rem', color: '#374151' }}>
          What-If Testing
        </span>
        <button style={TAB_STYLE(activeTab === 'trades')} onClick={() => setActiveTab('trades')}>
          Existing Trades
        </button>
        <button style={TAB_STYLE(activeTab === 'fixml')} onClick={() => setActiveTab('fixml')}>
          FIXML Message
        </button>
      </div>
      <div style={{ padding: 16 }}>
        {activeTab === 'trades' ? (
          <ExistingTradesTab ruleId={ruleId} />
        ) : (
          <FIXMLTab ruleId={ruleId} />
        )}
      </div>
    </div>
  );
};
