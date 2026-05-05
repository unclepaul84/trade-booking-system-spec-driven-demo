import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  BooleanField,
  DateField,
  ReferenceField,
  Edit,
  SimpleForm,
  TextInput,
  BooleanInput,
  ReferenceInput,
  SelectInput,
  Create,
  required,
} from 'react-admin';

export const UnderlyingList: React.FC = () => (
  <List perPage={25} sort={{ field: 'symbol', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <TextField source="symbol" />
      <TextField source="description" />
      <ReferenceField source="primary_exchange_id" reference="exchanges" label="Primary Exchange">
        <TextField source="mic" />
      </ReferenceField>
      <BooleanField source="active" />
      <DateField source="created_at" label="Created" showTime />
    </Datagrid>
  </List>
);

export const UnderlyingEdit: React.FC = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="symbol" validate={required()} />
      <TextInput source="description" fullWidth />
      <ReferenceInput source="primary_exchange_id" reference="exchanges">
        <SelectInput optionText="mic" label="Primary Exchange" />
      </ReferenceInput>
      <BooleanInput source="active" />
    </SimpleForm>
  </Edit>
);

export const UnderlyingCreate: React.FC = () => (
  <Create>
    <SimpleForm>
      <TextInput source="symbol" validate={required()} />
      <TextInput source="description" fullWidth />
      <ReferenceInput source="primary_exchange_id" reference="exchanges">
        <SelectInput optionText="mic" label="Primary Exchange" />
      </ReferenceInput>
      <BooleanInput source="active" defaultValue={true} />
    </SimpleForm>
  </Create>
);
