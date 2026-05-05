import React, { useState } from 'react';
import { Title, useNotify } from 'react-admin';
import { useNavigate } from 'react-router-dom';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

interface TradeForm {
  occ_symbol: string;
  side: 'Buy' | 'Sell';
  quantity: string;
  price: string;
  account_ref: string;
  exchange_mic: string;
  trade_date: string;
}

const INITIAL: TradeForm = {
  occ_symbol: '',
  side: 'Buy',
  quantity: '',
  price: '',
  account_ref: '',
  exchange_mic: '',
  trade_date: new Date().toISOString().slice(0, 10),
};

export const NewTrade: React.FC = () => {
  const [form, setForm] = useState<TradeForm>(INITIAL);
  const [loading, setLoading] = useState(false);
  const notify = useNotify();
  const navigate = useNavigate();

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch(`${apiBase}/trades`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...form,
          quantity: Number(form.quantity),
          price: Number(form.price),
          source: 'manual',
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        notify(err.detail ?? 'Failed to create trade', { type: 'error' });
        return;
      }
      const created = await res.json();
      notify('Trade created successfully', { type: 'success' });
      navigate(`/trades/${created.id}/show`);
    } catch {
      notify('Network error', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const fieldStyle: React.CSSProperties = { display: 'block', marginBottom: 16 };
  const inputStyle: React.CSSProperties = {
    display: 'block',
    marginTop: 4,
    padding: '8px 12px',
    borderRadius: 4,
    border: '1px solid #d1d5db',
    width: 320,
    fontSize: '1rem',
  };

  return (
    <div style={{ padding: 24, maxWidth: 480 }}>
      <Title title="New Trade (Manual Entry)" />
      <h2>New Trade</h2>
      <form onSubmit={handleSubmit}>
        <label style={fieldStyle}>
          OCC Symbol
          <input name="occ_symbol" style={inputStyle} value={form.occ_symbol} onChange={handleChange} required />
        </label>
        <label style={fieldStyle}>
          Side
          <select name="side" style={inputStyle} value={form.side} onChange={handleChange}>
            <option value="Buy">Buy</option>
            <option value="Sell">Sell</option>
          </select>
        </label>
        <label style={fieldStyle}>
          Quantity
          <input name="quantity" type="number" min="1" style={inputStyle} value={form.quantity} onChange={handleChange} required />
        </label>
        <label style={fieldStyle}>
          Price
          <input name="price" type="number" step="0.01" min="0.01" style={inputStyle} value={form.price} onChange={handleChange} required />
        </label>
        <label style={fieldStyle}>
          Account Ref
          <input name="account_ref" style={inputStyle} value={form.account_ref} onChange={handleChange} required />
        </label>
        <label style={fieldStyle}>
          Exchange MIC
          <input name="exchange_mic" style={inputStyle} value={form.exchange_mic} onChange={handleChange} required />
        </label>
        <label style={fieldStyle}>
          Trade Date
          <input name="trade_date" type="date" style={inputStyle} value={form.trade_date} onChange={handleChange} required />
        </label>
        <button
          type="submit"
          disabled={loading}
          style={{
            padding: '10px 24px',
            background: loading ? '#9ca3af' : '#3b82f6',
            color: '#fff',
            border: 'none',
            borderRadius: 4,
            cursor: loading ? 'not-allowed' : 'pointer',
            fontWeight: 600,
            fontSize: '1rem',
          }}
        >
          {loading ? 'Submitting…' : 'Submit Trade'}
        </button>
      </form>
    </div>
  );
};

export default NewTrade;
