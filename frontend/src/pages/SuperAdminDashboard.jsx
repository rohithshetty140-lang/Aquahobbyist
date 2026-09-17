import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { Store, Users, Settings, ClipboardList, RefreshCw } from 'lucide-react';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
export default function SuperAdminDashboard() {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [requests, setRequests] = useState([]);
  const [error, setError] = useState('');
  const load = async () => {
    setError('');
    try {
      const [s, r] = await Promise.all([axios.get(`${API}/super-admin/platform-stats`, { headers: getAuthHeaders() }), axios.get(`${API}/admin/role-requests/shop`, { headers: getAuthHeaders() })]);
      setStats(s.data); setRequests(r.data.filter(item => item.status === 'pending'));
    } catch (e) { setError(apiError(e, 'Unable to load platform data')); }
  };
  useEffect(() => { load(); }, [getAuthHeaders]);
  const metrics = stats ? [['shops', 'Registered shops', stats.shops.total - stats.shops.system], ['active-shops', 'Active shops', stats.shops.active], ['users', 'Users', stats.users.total], ['bookings', 'Bookings', stats.bookings.total], ['orders', 'Product orders', stats.orders.total], ['requests', 'Pending shop requests', requests.length]] : [];
  const navigation = [['shops', Store, 'Manage Shops', '/admin/shops'], ['shop-requests', ClipboardList, 'Shop Requests', '/admin/shop-requests'], ['users', Users, 'Global Users', '/admin/users'], ['settings', Settings, 'Platform Settings', '/super-admin/settings']];
  return <main className="min-h-screen bg-slate-50" data-testid="super-admin-dashboard"><CommonHeader title="Super Admin" /><div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
    <div className="flex items-center justify-between gap-3"><h1 className="text-2xl font-heading font-bold">Platform overview</h1><Button data-testid="platform-refresh" variant="outline" size="icon" aria-label="Refresh platform" onClick={load}><RefreshCw size={18} /></Button></div>
    {error && <p role="alert" className="text-red-700" data-testid="platform-error">{error}</p>}
    {!stats && !error && <p data-testid="platform-loading">Loading…</p>}
    <div className="grid grid-cols-2 md:grid-cols-3 gap-6">{metrics.map(([id, label, value]) => <div key={id} className="border-t-2 border-sky-200 pt-4 min-w-0"><p className="text-sm text-slate-500">{label}</p><p className="text-3xl font-semibold mt-2 break-words" data-testid={`platform-stat-${id}`}>{value.toLocaleString()}</p></div>)}</div>
    <nav className="grid grid-cols-1 sm:grid-cols-2 gap-4">{navigation.map(([id, Icon, label, route]) => <button key={id} data-testid={`superadmin-nav-${id}`} onClick={() => navigate(route)} className="text-left p-5 border bg-white rounded-lg flex items-center gap-3 hover:border-sky-500 transition-colors"><Icon size={22} className="text-sky-700" />{label}</button>)}</nav>
    {stats && <p className="text-xs text-slate-500" data-testid="platform-updated">Updated {new Date(stats.generated_at).toLocaleString()} · All-time totals, including preserved historical transactions.</p>}
  </div></main>;
}