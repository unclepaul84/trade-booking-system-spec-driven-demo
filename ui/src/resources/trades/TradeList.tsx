import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  NumberField,
  DateField,
  DateInput,
  SelectInput,
  Filter,
  TextInput,
  useRefresh,
  useRecordContext,
  TopToolbar,
  Button,
} from 'react-admin';
import SendIcon from '@mui/icons-material/Send';
import { useNavigate } from 'react-router-dom';
import { usePolling } from '../../hooks/usePolling';

const STATUS_CHOICES = [
  { id: 'PARSE_ERROR',       name: 'Parse Error' },
  { id: 'VALIDATION_FAILED', name: 'Validation Failed' },
  { id: 'PENDING_BOOKING',   name: 'Pending Booking' },
  { id: 'BOOKED',            name: 'Booked' },
  { id: 'REJECTED',          name: 'Rejected' },
  { id: 'DUPLICATE',         name: 'Duplicate' },
];

const TradeFilter: React.FC = (props) => (
  <Filter {...props}>
    <SelectInput source="status" choices={STATUS_CHOICES} alwaysOn />
    <TextInput source="occ_symbol" label="OCC Symbol" alwaysOn />
    <TextInput source="account_ref" label="Account" />
    <SelectInput source="source" choices={[{ id: 'kafka', name: 'Kafka' }, { id: 'manual', name: 'Manual' }]} />
    <DateInput source="trade_date_from" label="Trade Date From" />
    <DateInput source="trade_date_to" label="Trade Date To" />
  </Filter>
);

const STATUS_COLOR: Record<string, string> = {
  PARSE_ERROR: '#ef4444',
  VALIDATION_FAILED: '#f97316',
  PENDING_BOOKING: '#3b82f6',
  BOOKED: '#22c55e',
  REJECTED: '#6b7280',
  DUPLICATE: '#a855f7',
};

const StatusBadge: React.FC = () => {
  const record = useRecordContext();
  const status = record?.status ?? '';
  const color = STATUS_COLOR[status] ?? '#6b7280';
  return (
    <span style={{ color, fontWeight: 600 }}>{status}</span>
  );
};

const TradeListActions: React.FC = () => {
  const navigate = useNavigate();
  return (
    <TopToolbar>
      <Button
        label="Simulate FIXML"
        onClick={() => navigate('/simulate-fixml')}
      >
        <SendIcon />
      </Button>
    </TopToolbar>
  );
};

export const TradeList: React.FC = () => {
  const refresh = useRefresh();
  usePolling(refresh, 3000);

  return (
    <List
      perPage={25}
      sort={{ field: 'created_at', order: 'DESC' }}
      filters={<TradeFilter />}
      actions={<TradeListActions />}
    >
      <Datagrid rowClick="show">
        <TextField source="occ_symbol" label="OCC Symbol" />
        <TextField source="side" label="Buy Side" />
        <TextField source="account_ref" label="Buy Acct" />
        <TextField source="contra_side" label="Sell Side" />
        <TextField source="contra_account_ref" label="Sell Acct" />
        <NumberField source="quantity" />
        <NumberField source="price" options={{ minimumFractionDigits: 2 }} />
        <TextField source="exchange_mic" label="Exchange" />
        <DateField source="trade_date" label="Trade Date" />
        <TextField source="source" />
        <StatusBadge />
        <DateField source="created_at" label="Created" showTime />
      </Datagrid>
    </List>
  );
};
