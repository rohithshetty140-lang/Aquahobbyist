import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Check, X } from 'lucide-react';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
const API = `${process.env.REACT_APP_BACKEND_URL}/api/workforce/leave`;
export const OwnerLeaveRequests = () => {
  const { getAuthHeaders } = useAuth(); const [items, setItems] = useState([]); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const load = useCallback(() => axios.get(API, { headers: getAuthHeaders() }).then(r => setItems(r.data)).catch(e => setError(apiError(e))), [getAuthHeaders]);
  useEffect(() => { load(); const interval = setInterval(() => { if (!document.hidden) load(); }, 30000); return () => clearInterval(interval); }, [load]);
  const decide = async (id, status) => { setBusy(true); try { await axios.patch(`${API}/${id}`, { status }, { headers: getAuthHeaders() }); await load(); } catch (e) { setError(apiError(e)); } finally { setBusy(false); } };
  if (!items.length && !error) return null;
  return <section className="space-y-3" data-testid="owner-leave-requests"><h2 className="font-semibold">Leave requests</h2>{error && <p role="alert" data-testid="owner-leave-error" className="text-red-700 text-sm">{error}</p>}{items.map(item => <article key={item.id} className="p-4 border border-amber-300 bg-amber-50 rounded-lg flex flex-wrap gap-3 items-center" data-testid={`owner-leave-${item.id}`}><div className="flex-1 min-w-0"><p className="font-semibold break-words">{item.staff_name}</p><p className="text-sm text-slate-600">{item.date} · {item.reason}</p></div><Button variant="outline" disabled={busy} aria-label="Decline leave" data-testid={`decline-leave-${item.id}`} onClick={() => decide(item.id, 'declined')}><X size={18} /></Button><Button disabled={busy} className="bg-emerald-700" data-testid={`approve-leave-${item.id}`} onClick={() => decide(item.id, 'approved')}><Check size={18} className="mr-1" />Approve</Button></article>)}</section>;
};