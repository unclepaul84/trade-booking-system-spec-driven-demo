import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  BooleanField,
  DateField,
  Edit,
  SimpleForm,
  TextInput,
  BooleanInput,
  SelectInput,
  Create,
  required,
} from 'react-admin';

const ACCOUNT_TYPE_CHOICES = [
  { id: 'customer',    name: 'Customer' },
  { id: 'proprietary', name: 'Proprietary' },
  { id: 'market-maker', name: 'Market Maker' },
];

export const AccountList: React.FC = () => (
  <List perPage={25} sort={{ field: 'account_id', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <TextField source="account_id" label="Account ID" />
      <TextField source="account_name" label="Name" />
      <TextField source="account_type" label="Type" />
      <TextField source="clearing_firm" label="Clearing Firm" />
      <BooleanField source="active" />
      <DateField source="created_at" label="Created" showTime />
    </Datagrid>
  </List>
);

export const AccountEdit: React.FC = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="account_id" label="Account ID" validate={required()} />
      <TextInput source="account_name" label="Account Name" validate={required()} />
      <SelectInput source="account_type" label="Account Type" choices={ACCOUNT_TYPE_CHOICES} validate={required()} />
      <TextInput source="clearing_firm" label="Clearing Firm" />
      <BooleanInput source="active" />
    </SimpleForm>
  </Edit>
);

export const AccountCreate: React.FC = () => (
  <Create>
    <SimpleForm>
      <TextInput source="account_id" label="Account ID" validate={required()} />
      <TextInput source="account_name" label="Account Name" validate={required()} />
      <SelectInput source="account_type" label="Account Type" choices={ACCOUNT_TYPE_CHOICES} validate={required()} />
      <TextInput source="clearing_firm" label="Clearing Firm" />
      <BooleanInput source="active" defaultValue={true} />
    </SimpleForm>
  </Create>
);
