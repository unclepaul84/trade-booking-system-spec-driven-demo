import React from 'react';
import {
  Edit,
  SimpleForm,
  TextInput,
  NumberInput,
  DateInput,
  SelectInput,
  required,
} from 'react-admin';

const SIDE_CHOICES = [
  { id: 'Buy', name: 'Buy' },
  { id: 'Sell', name: 'Sell' },
];

export const TradeEdit: React.FC = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="occ_symbol" label="OCC Symbol" validate={required()} fullWidth />
      <SelectInput source="side" label="Buy Side" choices={SIDE_CHOICES} validate={required()} />
      <TextInput source="account_ref" label="Buy Account Ref" validate={required()} />
      <SelectInput source="contra_side" label="Sell Side" choices={SIDE_CHOICES} validate={required()} />
      <TextInput source="contra_account_ref" label="Sell Account Ref" validate={required()} />
      <NumberInput source="quantity" validate={required()} />
      <NumberInput source="price" validate={required()} />
      <TextInput source="exchange_mic" label="Exchange MIC" validate={required()} />
      <DateInput source="trade_date" label="Trade Date" validate={required()} />
    </SimpleForm>
  </Edit>
);
