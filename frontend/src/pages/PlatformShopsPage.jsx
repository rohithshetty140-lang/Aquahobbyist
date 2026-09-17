import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { ArrowLeft, Settings } from 'lucide-react';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
export default function PlatformShopsPage() {
  const { getAuthHeaders } = useAuth(); const navigate = useNavigate();
  const [data, setData] = useState({ shops: [], total_pages: 1 }); const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null); const [reason, setReason] = useState('');
  const [timezone, setTimezone] = useState(''); const [status, setStatus] = useState('');
  const [error, setError] = useState(''); const [saving, setSaving] = useState(false);
  const load = useCallback(async () => { try { const r = await axios.get(`${API}/super-admin/shops`, { headers: getAuthHeaders(), params: { page } }); setData(r.data); } catch (e) { setError(apiError(e)); } }, [getAuthHeaders, page]);
  useEffect(() => { load(); }, [load]);
  const save = async e => {
    e.preventDefault(); setSaving(true); setError('');
    try {
      if (timezone !== editing.timezone) await axios.patch(`${API}/attendance/shop/${editing.id}/timezone`, { timezone }, { headers: getAuthHeaders() });
      if (status !== editing.status) await axios.patch(`${API}/super-admin/shops/${editing.id}/status`, { status, reason }, { headers: getAuthHeaders() });
      setEditing(null); await load();
    } catch (e) { setError(apiError(e)); } finally { setSaving(false); }
  };
  return <main className="min-h-screen bg-slate-50 p-4 sm:p-8" data-testid="platform-shops-page"><div className="max-w-5xl mx-auto space-y-6">
    <div className="flex gap-3 items-center"><Button variant="ghost" size="icon" aria-label="Back" data-testid="shops-back" onClick={() => navigate('/super-admin')}><ArrowLeft size={20} /></Button><h1 className="text-2xl font-heading font-bold">Manage Shops</h1></div>
    {error && !editing && <p role="alert" data-testid="shops-error" className="text-red-700">{error}</p>}
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">{data.shops.map(shop => <article key={shop.id} className="border bg-white p-5 rounded-lg min-w-0" data-testid={`platform-shop-${shop.id}`}><h2 className="font-semibold break-words">{shop.name}</h2><p className="text-sm my-2 capitalize" data-testid={`shop-status-${shop.id}`}>{shop.status} · {shop.timezone || 'Timezone not configured'}</p><p className="text-sm text-slate-500 break-words">{shop.city} {shop.address}</p><Button className="mt-4" variant="outline" data-testid={`manage-shop-${shop.id}`} onClick={() => { setEditing(shop); setStatus(shop.status); setTimezone(shop.timezone || ''); setReason(''); setError(''); }}><Settings size={16} className="mr-2" />Manage</Button></article>)}</div>
    {data.total_pages > 1 && <div className="flex gap-2"><Button data-testid="shops-previous" disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</Button><Button data-testid="shops-next" disabled={page >= data.total_pages} onClick={() => setPage(p => p + 1)}>Next</Button></div>}
    <Dialog open={Boolean(editing)} onOpenChange={v => !v && !saving && setEditing(null)}><DialogContent className="w-[calc(100%-2rem)] max-w-md" data-testid="shop-management-dialog"><DialogHeader><DialogTitle>Manage shop</DialogTitle><DialogDescription>{editing?.name}</DialogDescription></DialogHeader><form onSubmit={save} className="space-y-4">
      <label className="block text-sm">Status<select data-testid="shop-status-select" className="border rounded-md p-2 w-full mt-2" value={status} onChange={e => setStatus(e.target.value)}><option value="active">Active</option><option value="suspended">Suspended</option></select></label>
      <label className="block text-sm">IANA timezone<Input data-testid="shop-timezone-input" className="mt-2" value={timezone} onChange={e => setTimezone(e.target.value)} required /></label>
      {status !== editing?.status && <label className="block text-sm">Reason<Input data-testid="shop-status-reason" value={reason} minLength={3} required onChange={e => setReason(e.target.value)} /></label>}
      {error && <p role="alert" className="text-sm text-red-700" data-testid="shop-management-error">{error}</p>}<Button data-testid="shop-management-save" disabled={saving} type="submit">{saving ? 'Saving…' : 'Save changes'}</Button>
    </form></DialogContent></Dialog>
  </div></main>;
}