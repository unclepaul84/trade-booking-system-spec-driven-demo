import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  NumberField,
  useRefresh,
} from 'react-admin';
import { usePolling } from '../../hooks/usePolling';

export const RawMessageList: React.FC = () => {
  const refresh = useRefresh();
  usePolling(refresh, 3000);

  return (
    <List perPage={25} sort={{ field: 'received_at', order: 'DESC' }}>
      <Datagrid rowClick="show">
        <TextField source="id" />
        <TextField source="kafka_topic" label="Topic" />
        <NumberField source="kafka_offset" label="Offset" />
        <NumberField source="kafka_partition" label="Partition" />
        <TextField source="trade_id" label="Trade ID" />
        <DateField source="received_at" label="Received" showTime />
      </Datagrid>
    </List>
  );
};
