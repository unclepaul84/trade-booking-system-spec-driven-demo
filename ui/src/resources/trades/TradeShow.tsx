import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  NumberField,
  DateField,
  useRecordContext,
  useNotify,
  useRefresh,
  Link,
} from 'react-admin';
import { ValidationErrorsList } from '../../components/ValidationErrorsList';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

const TradeActions: React.FC = () => {
  const record = useRecordContext();
  const notify = useNotify();
  const refresh = useRefresh();

  const handleAction = async (action: 'book' | 'reject' | 'revalidate') => {
    if (!record) return;
    let body: BodyInit | undefined;
    let url = `${apiBase}/trades/${record.id}/${action}`;

    if (action === 'reject') {
      const reason = prompt('Rejection reason:');
      if (!reason) return;
      body = JSON.stringify({ rejection_reason: reason });
    }

    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        notify(err.detail ?? `Failed to ${action}`, { type: 'error' });
        return;
      }
      notify(`Trade ${action}ed successfully`, { type: 'success' });
      refresh();
    } catch {
      notify(`Network error during ${action}`, { type: 'error' });
    }
  };

  if (!record) return null;

  const btnStyle = (color: string): React.CSSProperties => ({
    marginRight: 8,
    padding: '6px 14px',
    background: color,
    color: '#fff',
    border: 'none',
    borderRadius: 4,
    cursor: 'pointer',
    fontWeight: 600,
  });

  return (
    <div style={{ margin: '16px 0', display: 'flex', flexWrap: 'wrap', gap: 4 }}>
      {record.status === 'PENDING_BOOKING' && (
        <button style={btnStyle('#22c55e')} onClick={() => handleAction('book')}>Book</button>
      )}
      {record.status !== 'BOOKED' && record.status !== 'DUPLICATE' && (
        <button style={btnStyle('#ef4444')} onClick={() => handleAction('reject')}>Reject</button>
      )}
      {(record.status === 'VALIDATION_FAILED' || record.status === 'PENDING_BOOKING') && (
        <button style={btnStyle('#3b82f6')} onClick={() => handleAction('revalidate')}>Revalidate</button>
      )}
    </div>
  );
};

const ValidationErrors: React.FC = () => {
  const record = useRecordContext();
  return <ValidationErrorsList errors={record?.validation_errors} />;
};

const DuplicateLink: React.FC = () => {
  const record = useRecordContext();
  if (!record?.duplicate_of_id) return null;
  return (
    <span>
      Duplicate of: <Link to={`/trades/${record.duplicate_of_id}/show`}>{record.duplicate_of_id}</Link>
    </span>
  );
};

const RawMessageLink: React.FC = () => {
  const record = useRecordContext();
  if (!record?.raw_message_id) return null;
  return (
    <span>
      Raw Message: <Link to={`/raw-messages/${record.raw_message_id}/show`}>{record.raw_message_id}</Link>
    </span>
  );
};

// ── Auto-Action History ────────────────────────────────────────────────────────

interface AuditEntry {
  id: string;
  rule_name: string;
  action_taken: string;
  rejection_reason: string | null;
  fired_at: string;
}

const AutoActionHistory: React.FC = () => {
  const record = useRecordContext();
  const [entries, setEntries] = React.useState<AuditEntry[] | null>(null);
  const [expanded, setExpanded] = React.useState(false);

  React.useEffect(() => {
    if (!record?.id || !expanded) return;
    fetch(`${apiBase}/auto-action-rules/audit-log?trade_id=${record.id}&limit=20`)
      .then((r) => r.json())
      .then((data) => setEntries(Array.isArray(data) ? data : []))
      .catch(() => setEntries([]));
  }, [record?.id, expanded]);

  if (!record) return null;

  const ACTION_COLOR = (action: string) =>
    action === 'book' ? '#16a34a' : action === 'reject' ? '#dc2626' : '#6b7280';

  return (
    <div style={{ marginTop: 8 }}>
      <button
        onClick={() => setExpanded((e) => !e)}
        style={{
          padding: '6px 14px',
          background: '#f9fafb',
          border: '1px solid #e5e7eb',
          borderRadius: 4,
          cursor: 'pointer',
          fontWeight: 600,
          fontSize: '0.85rem',
          color: '#374151',
          display: 'flex',
          alignItems: 'center',
          gap: 6,
        }}
      >
        ⚡ Auto-Action History {expanded ? '▲' : '▼'}
      </button>

      {expanded && (
        <div style={{ marginTop: 8, border: '1px solid #e5e7eb', borderRadius: 6, overflow: 'hidden' }}>
          {entries === null && (
            <p style={{ padding: '12px 16px', color: '#6b7280', margin: 0 }}>Loading…</p>
          )}
          {entries !== null && entries.length === 0 && (
            <p style={{ padding: '12px 16px', color: '#9ca3af', margin: 0, fontStyle: 'italic' }}>
              No auto-action history for this trade.
            </p>
          )}
          {entries !== null && entries.length > 0 && (
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ background: '#f9fafb', borderBottom: '1px solid #e5e7eb' }}>
                  <th style={{ padding: '8px 12px', textAlign: 'left', color: '#6b7280', fontWeight: 600 }}>Time</th>
                  <th style={{ padding: '8px 12px', textAlign: 'left', color: '#6b7280', fontWeight: 600 }}>Rule</th>
                  <th style={{ padding: '8px 12px', textAlign: 'left', color: '#6b7280', fontWeight: 600 }}>Action</th>
                  <th style={{ padding: '8px 12px', textAlign: 'left', color: '#6b7280', fontWeight: 600 }}>Reason</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((e) => (
                  <tr key={e.id} style={{ borderBottom: '1px solid #f3f4f6' }}>
                    <td style={{ padding: '8px 12px', color: '#6b7280', whiteSpace: 'nowrap' }}>
                      {new Date(e.fired_at).toLocaleString()}
                    </td>
                    <td style={{ padding: '8px 12px', fontWeight: 500 }}>{e.rule_name}</td>
                    <td style={{ padding: '8px 12px' }}>
                      <span
                        style={{
                          color: ACTION_COLOR(e.action_taken),
                          fontWeight: 600,
                          textTransform: 'capitalize',
                        }}
                      >
                        {e.action_taken}
                      </span>
                    </td>
                    <td style={{ padding: '8px 12px', color: '#6b7280' }}>
                      {e.rejection_reason ?? '–'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
};

export const TradeShow: React.FC = () => (
  <Show>
    <SimpleShowLayout>
      <TradeActions />
      <TextField source="id" />
      <TextField source="status" />
      <TextField source="source" />
      <TextField source="occ_symbol" label="OCC Symbol" />
      <TextField source="side" label="Buy Side" />
      <TextField source="account_ref" label="Buy Account Ref" />
      <TextField source="contra_side" label="Sell Side" />
      <TextField source="contra_account_ref" label="Sell Account Ref" />
      <NumberField source="price" options={{ minimumFractionDigits: 2 }} />
      <NumberField source="quantity" />
      <NumberField source="price" options={{ minimumFractionDigits: 2 }} />
      <TextField source="exchange_mic" label="Exchange MIC" />
      <DateField source="trade_date" label="Trade Date" />
      <TextField source="report_id" label="Report ID" />
      <TextField source="exec_id" label="Exec ID" />
      <TextField source="cl_ord_id" label="CL Ord ID" />
      <TextField source="rejection_reason" label="Rejection Reason" />
      <DateField source="booked_at" label="Booked At" showTime />
      <DateField source="created_at" label="Created" showTime />
      <DateField source="updated_at" label="Updated" showTime />
      <DuplicateLink />
      <RawMessageLink />
      <ValidationErrors />
      <AutoActionHistory />
    </SimpleShowLayout>
  </Show>
);
