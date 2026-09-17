import { useState, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Store, Check } from 'lucide-react';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
const API = `${process.env.REACT_APP_BACKEND_URL}/api/staff-invitations`;
export const PendingInvitations = () => {
  const { getAuthHeaders } = useAuth(); const [items, setItems] = useState([]); const [busy, setBusy] = useState(''); const [error, setError] = useState('');
  useEffect(() => { axios.get(`${API}/my`, { headers: getAuthHeaders() }).then(r => setItems(r.data)).catch(e => setError(apiError(e))); }, [getAuthHeaders]);
  const respond = async (id, action) => {
    setBusy(id); setError('');
    try { const r = await axios.post(`${API}/${id}/${action}`, {}, { headers: getAuthHeaders() }); if (action === 'accept') { localStorage.setItem('token', r.data.token); window.location.assign('/staff'); } else setItems(list => list.filter(i => i.id !== id)); }
    catch (e) { setError(apiError(e)); } finally { setBusy(''); }
  };
  return <div className="space-y-3">{error && <p className="text-red-700 text-sm" role="alert" data-testid="invitation-error">{error}</p>}{items.map(item => <article key={item.id} className="border border-emerald-300 bg-emerald-50 rounded-lg p-5" data-testid={`staff-invitation-${item.id}`}><p className="text-xs font-semibold text-emerald-800">PENDING REQUEST</p><h2 className="font-semibold mt-2 break-words flex items-start gap-2"><Store size={20} className="shrink-0" />{item.shop_name}</h2><div className="flex gap-3 mt-4"><Button data-testid={`accept-invitation-${item.id}`} disabled={Boolean(busy)} onClick={() => respond(item.id, 'accept')} className="bg-emerald-700 hover:bg-emerald-800 h-12 flex-1"><Check size={20} className="mr-2" />{busy === item.id ? 'Joining…' : 'Accept'}</Button><Button variant="outline" data-testid={`decline-invitation-${item.id}`} disabled={Boolean(busy)} onClick={() => respond(item.id, 'decline')}>Decline</Button></div></article>)}</div>;
};