import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  NumberField,
  DateField,
  BooleanField,
  ReferenceField,
  Edit,
  SimpleForm,
  TextInput,
  NumberInput,
  DateInput,
  BooleanInput,
  ReferenceInput,
  SelectInput,
  Create,
  required,
} from 'react-admin';

const PUT_CALL_CHOICES = [
  { id: 'C', name: 'Call' },
  { id: 'P', name: 'Put' },
];

export const OptionSeriesList: React.FC = () => (
  <List perPage={25} sort={{ field: 'occ_symbol', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <TextField source="occ_symbol" label="OCC Symbol" />
      <ReferenceField source="underlying_id" reference="underlyings" label="Underlying">
        <TextField source="symbol" />
      </ReferenceField>
      <TextField source="put_call" label="Type" />
      <NumberField source="strike_price" label="Strike" options={{ minimumFractionDigits: 2 }} />
      <DateField source="expiration_date" label="Expiry" />
      <ReferenceField source="listed_exchange_id" reference="exchanges" label="Exchange">
        <TextField source="mic" />
      </ReferenceField>
      <BooleanField source="active" />
    </Datagrid>
  </List>
);

export const OptionSeriesEdit: React.FC = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="occ_symbol" label="OCC Symbol" validate={required()} fullWidth />
      <ReferenceInput source="underlying_id" reference="underlyings">
        <SelectInput optionText="symbol" label="Underlying" validate={required()} />
      </ReferenceInput>
      <SelectInput source="put_call" label="Put/Call" choices={PUT_CALL_CHOICES} validate={required()} />
      <NumberInput source="strike_price" label="Strike Price" validate={required()} />
      <DateInput source="expiration_date" label="Expiration Date" validate={required()} />
      <NumberInput source="lot_size" label="Lot Size" defaultValue={100} />
      <ReferenceInput source="listed_exchange_id" reference="exchanges">
        <SelectInput optionText="mic" label="Listed Exchange" />
      </ReferenceInput>
      <BooleanInput source="active" />
    </SimpleForm>
  </Edit>
);

export const OptionSeriesCreate: React.FC = () => (
  <Create>
    <SimpleForm>
      <TextInput source="occ_symbol" label="OCC Symbol" validate={required()} fullWidth />
      <ReferenceInput source="underlying_id" reference="underlyings">
        <SelectInput optionText="symbol" label="Underlying" validate={required()} />
      </ReferenceInput>
      <SelectInput source="put_call" label="Put/Call" choices={PUT_CALL_CHOICES} validate={required()} />
      <NumberInput source="strike_price" label="Strike Price" validate={required()} />
      <DateInput source="expiration_date" label="Expiration Date" validate={required()} />
      <NumberInput source="lot_size" label="Lot Size" defaultValue={100} />
      <ReferenceInput source="listed_exchange_id" reference="exchanges">
        <SelectInput optionText="mic" label="Listed Exchange" />
      </ReferenceInput>
      <BooleanInput source="active" defaultValue={true} />
    </SimpleForm>
  </Create>
);
