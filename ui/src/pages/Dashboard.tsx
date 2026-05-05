import React, { useEffect, useState } from 'react';
import { Title } from 'react-admin';
import { KafkaStatusIndicator } from '../components/KafkaStatusIndicator';

const apiBase = (import.meta.env.VITE_API_URL ?? '') + '/api';

interface DashboardData {
  trade_counts: Record<string, number>;
  recent_activity: Array<{
    id: string;
    occ_symbol: string;
    status: string;
    updated_at: string;
  }>;
}

const STATUS_COLOR: Record<string, string> = {
  PARSE_ERROR: '#ef4444',
  VALIDATION_FAILED: '#f97316',
  PENDING_BOOKING: '#3b82f6',
  BOOKED: '#22c55e',
  REJECTED: '#6b7280',
  DUPLICATE: '#a855f7',
};

const StatCard: React.FC<{ label: string; value: number; color: string }> = ({ label, value, color }) => (
  <div
    style={{
      background: '#fff',
      border: `2px solid ${color}`,
      borderRadius: 8,
      padding: '20px 24px',
      minWidth: 140,
      textAlign: 'center',
    }}
  >
    <div style={{ fontSize: '2rem', fontWeight: 700, color }}>{value}</div>
    <div style={{ fontSize: '0.85rem', color: '#374151', marginTop: 4 }}>{label}</div>
  </div>
);

export const Dashboard: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);

  useEffect(() => {
    const fetch_ = async () => {
      try {
        const res = await fetch(`${apiBase}/dashboard`);
        if (res.ok) setData(await res.json());
      } catch { /* ignore */ }
    };
    fetch_();
    const timer = setInterval(fetch_, 3000);
    return () => clearInterval(timer);
  }, []);

  const counts = data?.trade_counts ?? {};
  const ALL_STATUSES = ['PARSE_ERROR', 'VALIDATION_FAILED', 'PENDING_BOOKING', 'BOOKED', 'REJECTED', 'DUPLICATE'];

  return (
    <div style={{ padding: 24 }}>
      <Title title="Dashboard" />
      <div style={{ marginBottom: 20 }}>
        <KafkaStatusIndicator />
      </div>

      <h2 style={{ marginBottom: 12 }}>Trade Counts</h2>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, marginBottom: 32 }}>
        {ALL_STATUSES.map((s) => (
          <StatCard key={s} label={s.replace(/_/g, ' ')} value={counts[s] ?? 0} color={STATUS_COLOR[s]} />
        ))}
      </div>

      <h2 style={{ marginBottom: 12 }}>Recent Activity</h2>
      <table style={{ borderCollapse: 'collapse', width: '100%', maxWidth: 800 }}>
        <thead>
          <tr style={{ background: '#f1f5f9' }}>
            <th style={{ padding: '8px 12px', textAlign: 'left' }}>OCC Symbol</th>
            <th style={{ padding: '8px 12px', textAlign: 'left' }}>Status</th>
            <th style={{ padding: '8px 12px', textAlign: 'left' }}>Updated At</th>
          </tr>
        </thead>
        <tbody>
          {(data?.recent_activity ?? []).map((row) => (
            <tr key={row.id} style={{ borderBottom: '1px solid #e2e8f0' }}>
              <td style={{ padding: '8px 12px' }}>{row.occ_symbol}</td>
              <td style={{ padding: '8px 12px', color: STATUS_COLOR[row.status] ?? '#374151', fontWeight: 600 }}>
                {row.status}
              </td>
              <td style={{ padding: '8px 12px', color: '#6b7280' }}>
                {new Date(row.updated_at).toLocaleString()}
              </td>
            </tr>
          ))}
          {(data?.recent_activity ?? []).length === 0 && (
            <tr>
              <td colSpan={3} style={{ padding: '16px 12px', color: '#9ca3af', textAlign: 'center' }}>
                No recent activity
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

export default Dashboard;
