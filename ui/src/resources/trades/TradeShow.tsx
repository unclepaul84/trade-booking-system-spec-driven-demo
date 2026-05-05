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
    </SimpleShowLayout>
  </Show>
);
