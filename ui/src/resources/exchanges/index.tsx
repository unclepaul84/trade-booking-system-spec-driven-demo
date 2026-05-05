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
  Create,
  required,
} from 'react-admin';

export const ExchangeList: React.FC = () => (
  <List perPage={25} sort={{ field: 'mic', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <TextField source="mic" label="MIC" />
      <TextField source="short_name" label="Short Name" />
      <TextField source="full_name" label="Full Name" />
      <BooleanField source="active" />
      <DateField source="created_at" label="Created" showTime />
    </Datagrid>
  </List>
);

export const ExchangeEdit: React.FC = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="mic" label="MIC" validate={required()} />
      <TextInput source="short_name" label="Short Name" validate={required()} />
      <TextInput source="full_name" label="Full Name" validate={required()} />
      <BooleanInput source="active" />
    </SimpleForm>
  </Edit>
);

export const ExchangeCreate: React.FC = () => (
  <Create>
    <SimpleForm>
      <TextInput source="mic" label="MIC" validate={required()} />
      <TextInput source="short_name" label="Short Name" validate={required()} />
      <TextInput source="full_name" label="Full Name" validate={required()} />
      <BooleanInput source="active" defaultValue={true} />
    </SimpleForm>
  </Create>
);
