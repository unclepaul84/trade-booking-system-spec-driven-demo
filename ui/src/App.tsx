import React from 'react';
import {
  Admin,
  Resource,
  CustomRoutes,
  Layout,
  Menu,
  MenuItemLink,
  useResourceDefinitions,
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

const CustomMenu: React.FC = () => {
  const resources = useResourceDefinitions();
  return (
    <Menu>
      <Menu.DashboardItem />
      {Object.keys(resources).map((name) => (
        <Menu.ResourceItem key={name} name={name} />
      ))}
      <MenuItemLink
        to="/simulate-fixml"
        primaryText="Simulate FIXML"
        leftIcon={<span style={{ fontSize: '1.1rem' }}>📨</span>}
      />
    </Menu>
  );
};

const CustomLayout: React.FC<React.ComponentProps<typeof Layout>> = (props) => (
  <Layout {...props} menu={CustomMenu} />
);

const App: React.FC = () => (
  <Admin dataProvider={dataProvider} dashboard={Dashboard} title="Options Trade Booking" layout={CustomLayout}>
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
    </CustomRoutes>
  </Admin>
);

export default App;
