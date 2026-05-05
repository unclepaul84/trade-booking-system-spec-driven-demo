import React from 'react';
import {
  Admin,
  Resource,
  CustomRoutes,
  Layout,
} from 'react-admin';
import { Route } from 'react-router-dom';
import { dataProvider } from './dataProvider';

import { ExchangeList, ExchangeEdit, ExchangeCreate } from './resources/exchanges';
import { UnderlyingList, UnderlyingEdit, UnderlyingCreate } from './resources/underlyings';
import { OptionSeriesList, OptionSeriesEdit, OptionSeriesCreate } from './resources/optionSeries';
import { AccountList, AccountEdit, AccountCreate } from './resources/accounts';
import { TradeList, TradeShow, TradeEdit } from './resources/trades';
import { RawMessageList, RawMessageShow } from './resources/rawMessages';

import { Dashboard } from './pages/Dashboard';
import { NewTrade } from './pages/NewTrade';
import { Settings } from './pages/Settings';
import { SimulateFIXML } from './pages/SimulateFIXML';
import { AutoActionRules } from './pages/AutoActionRules';
import { AutoActionRuleEditor } from './pages/AutoActionRuleEditor';
import { AppMenu } from './components/AppMenu';
import { CustomAppBar } from './components/CustomAppBar';

const AppLayout = (props: any) => <Layout {...props} menu={AppMenu} appBar={CustomAppBar} />;

const App: React.FC = () => (
  <Admin dataProvider={dataProvider} dashboard={Dashboard} title="Options Trade Booking" layout={AppLayout}>
    <Resource
      name="exchanges"
      list={ExchangeList}
      edit={ExchangeEdit}
      create={ExchangeCreate}
      options={{ label: 'Exchanges' }}
    />
    <Resource
      name="underlyings"
      list={UnderlyingList}
      edit={UnderlyingEdit}
      create={UnderlyingCreate}
      options={{ label: 'Underlyings' }}
    />
    <Resource
      name="option-series"
      list={OptionSeriesList}
      edit={OptionSeriesEdit}
      create={OptionSeriesCreate}
      options={{ label: 'Option Series' }}
    />
    <Resource
      name="accounts"
      list={AccountList}
      edit={AccountEdit}
      create={AccountCreate}
      options={{ label: 'Accounts' }}
    />
    <Resource
      name="trades"
      list={TradeList}
      show={TradeShow}
      edit={TradeEdit}
      options={{ label: 'Trades' }}
    />
    <Resource
      name="raw-messages"
      list={RawMessageList}
      show={RawMessageShow}
      options={{ label: 'Raw Messages' }}
    />
    <CustomRoutes>
      <Route path="/trades/new" element={<NewTrade />} />
      <Route path="/settings" element={<Settings />} />
      <Route path="/simulate-fixml" element={<SimulateFIXML />} />
      <Route path="/auto-action-rules" element={<AutoActionRules />} />
      <Route path="/auto-action-rules/new" element={<AutoActionRuleEditor mode="create" />} />
      <Route path="/auto-action-rules/:id/edit" element={<AutoActionRuleEditor mode="edit" />} />
    </CustomRoutes>
  </Admin>
);

export default App;
