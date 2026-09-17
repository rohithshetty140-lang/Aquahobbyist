import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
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
  const [resetPhone, setResetPhone] = useState(''); const [resetPin4, setResetPin4] = useState('');
  const [resetBusy, setResetBusy] = useState(false); const [resetError, setResetError] = useState(''); const [resetNotice, setResetNotice] = useState('');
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
  const resetPin = async e => {
    e.preventDefault(); setResetBusy(true); setResetError(''); setResetNotice('');
    try {
      const r = await axios.post(`${API}/auth/admin/reset-pin`, { phone: resetPhone, new_pin: resetPin4 }, { headers: getAuthHeaders() });
      setResetNotice(r.data.message); setResetPhone(''); setResetPin4('');
    } catch (e2) { setResetError(apiError(e2, 'Unable to reset this PIN')); } finally { setResetBusy(false); }
  };
  return <main className="min-h-screen bg-slate-50" data-testid="super-admin-dashboard"><CommonHeader title="Super Admin" /><div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
    <div className="flex items-center justify-between gap-3"><h1 className="text-2xl font-heading font-bold">Platform overview</h1><Button data-testid="platform-refresh" variant="outline" size="icon" aria-label="Refresh platform" onClick={load}><RefreshCw size={18} /></Button></div>
    {error && <p role="alert" className="text-red-700" data-testid="platform-error">{error}</p>}
    {!stats && !error && <p data-testid="platform-loading">Loading…</p>}
    <div className="grid grid-cols-2 md:grid-cols-3 gap-6">{metrics.map(([id, label, value]) => <div key={id} className="border-t-2 border-sky-200 pt-4 min-w-0"><p className="text-sm text-slate-500">{label}</p><p className="text-3xl font-semibold mt-2 break-words" data-testid={`platform-stat-${id}`}>{value.toLocaleString()}</p></div>)}</div>
    <nav className="grid grid-cols-1 sm:grid-cols-2 gap-4">{navigation.map(([id, Icon, label, route]) => <button key={id} data-testid={`superadmin-nav-${id}`} onClick={() => navigate(route)} className="text-left p-5 border bg-white rounded-lg flex items-center gap-3 hover:border-sky-500 transition-colors"><Icon size={22} className="text-sky-700" />{label}</button>)}</nav>
    {stats && <p className="text-xs text-slate-500" data-testid="platform-updated">Updated {new Date(stats.generated_at).toLocaleString()} · All-time totals, including preserved historical transactions.</p>}
    <section className="border bg-white rounded-lg p-5 space-y-4" data-testid="admin-pin-reset">
      <div><h2 className="font-heading text-lg font-semibold">Reset a member's PIN</h2><p className="text-sm text-slate-500">Use this when a member cannot answer their recovery question.</p></div>
      <form onSubmit={resetPin} className="grid grid-cols-1 sm:grid-cols-[1fr_140px_auto] gap-3 items-end">
        <label className="block text-sm space-y-2"><span>Mobile number</span><Input data-testid="reset-pin-phone" type="tel" inputMode="numeric" required pattern="[0-9]{10}" maxLength={10} value={resetPhone} onChange={e => setResetPhone(e.target.value.replace(/\D/g, '').slice(0, 10))} /></label>
        <label className="block text-sm space-y-2"><span>New 4-digit PIN</span><Input data-testid="reset-pin-value" inputMode="numeric" required pattern="[0-9]{4}" maxLength={4} value={resetPin4} onChange={e => setResetPin4(e.target.value.replace(/\D/g, '').slice(0, 4))} /></label>
        <Button type="submit" data-testid="reset-pin-submit" disabled={resetBusy}>{resetBusy ? 'Resetting…' : 'Reset PIN'}</Button>
      </form>
      {resetError && <p role="alert" className="text-sm text-red-700" data-testid="reset-pin-error">{resetError}</p>}
      {resetNotice && <p role="status" className="text-sm text-emerald-700" data-testid="reset-pin-notice">{resetNotice}</p>}
    </section>
  </div></main>;
}