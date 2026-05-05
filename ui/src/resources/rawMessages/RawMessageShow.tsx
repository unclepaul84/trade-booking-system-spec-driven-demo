import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  NumberField,
  DateField,
  useRecordContext,
  Link,
} from 'react-admin';
import { XmlViewer } from '../../components/XmlViewer';

const RawXml: React.FC = () => {
  const record = useRecordContext();
  return <XmlViewer xml={record?.raw_xml} />;
};

const TradeLink: React.FC = () => {
  const record = useRecordContext();
  if (!record?.trade_id) return <span>—</span>;
  return <Link to={`/trades/${record.trade_id}/show`}>{record.trade_id}</Link>;
};

export const RawMessageShow: React.FC = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="kafka_topic" label="Topic" />
      <NumberField source="kafka_partition" label="Partition" />
      <NumberField source="kafka_offset" label="Offset" />
      <DateField source="received_at" label="Received At" showTime />
      <TradeLink />
      <RawXml />
    </SimpleShowLayout>
  </Show>
);
