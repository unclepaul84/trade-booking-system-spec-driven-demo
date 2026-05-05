import simpleRestProvider from 'ra-data-simple-rest';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

export const dataProvider = simpleRestProvider(apiBase, undefined, 'X-Total-Count');
