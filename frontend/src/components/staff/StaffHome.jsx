import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '@/context/AuthContext';
import { ProgressRing } from './ProgressRing';
import { AttendanceSlider } from './AttendanceSlider';
import { PendingInvitations } from './PendingInvitations';
import { MessageSquare } from 'lucide-react';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
export const StaffHome = () => {
  const { getAuthHeaders, user } = useAuth(); const [data, setData] = useState(null); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const load = useCallback(async () => { try { const r = await axios.get(`${API}/workforce/my/home`, { headers: getAuthHeaders() }); setData(r.data); setError(''); } catch (e) { setError(apiError(e)); } }, [getAuthHeaders]);
  useEffect(() => { load(); const interval = setInterval(() => { if (!document.hidden) load(); }, 30000); return () => clearInterval(interval); }, [load]);
  const attendance = async () => { setBusy(true); try { await axios.post(`${API}/attendance/${data.currently_checked_in ? 'check-out' : 'check-in'}`, {}, { headers: getAuthHeaders() }); await load(); } catch (e) { setError(apiError(e)); } finally { setBusy(false); } };
  const time = value => value ? new Intl.DateTimeFormat('en-IN', { timeZone: data.shop_timezone, hour: '2-digit', minute: '2-digit' }).format(new Date(value)) : '—';
  return <div className="space-y-7" data-testid="staff-home"><PendingInvitations /><section><p className="text-sm text-slate-500">Welcome, {user?.name}</p><h1 className="text-2xl font-heading font-bold mt-1">Your day, at a glance</h1></section>
    {error && <p role="alert" className="text-red-700" data-testid="staff-home-error">{error}</p>}
    {data ? <><section className="flex flex-col items-center gap-4 py-2"><ProgressRing value={data.progress} /><p className="text-2xl font-heading font-semibold text-center" data-testid="staff-task-summary">{data.tasks_total} tasks today.<br /><span className="text-emerald-700">{data.tasks_done} are done.</span></p></section>
      {data.daily_note && <section className="bg-yellow-50 border-l-4 border-yellow-400 p-4" data-testid="boss-daily-message"><h2 className="flex gap-2 items-center text-sm font-semibold mb-2"><MessageSquare size={17} />Manager’s note</h2><p className="text-sm whitespace-pre-wrap break-words">{data.daily_note}</p></section>}
      <dl className="grid grid-cols-2 gap-5 text-center border-y py-5"><div><dt className="text-xs text-slate-500">Check in</dt><dd className="text-xl font-semibold mt-1" data-testid="staff-home-check-in">{time(data.first_check_in)}</dd></div><div><dt className="text-xs text-slate-500">Check out</dt><dd className="text-xl font-semibold mt-1" data-testid="staff-home-check-out">{time(data.last_check_out)}</dd></div></dl>
      <div className="sticky bottom-24 bg-slate-50 py-2"><AttendanceSlider checkedIn={data.currently_checked_in} busy={busy} onConfirm={attendance} /></div>
    </> : !error && <p data-testid="staff-home-loading">Loading your day…</p>}
  </div>;
};