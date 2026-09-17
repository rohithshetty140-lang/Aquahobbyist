import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import { ProgressRing } from '@/components/staff/ProgressRing';
import { BossNoteEditor } from '@/components/staff/BossNoteEditor';
import { OwnerLeaveRequests } from '@/components/staff/OwnerLeaveRequests';
import { apiError } from '@/lib/apiError';
import { useAppBack } from '@/hooks/useAppBack';
import axios from 'axios';
import './owner-attendance.css';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const hours = minutes => `${Math.floor(minutes / 60)}h ${Math.floor(minutes % 60)}m`;
export default function OwnerAttendancePage() {
  const back = useAppBack();
  const { getAuthHeaders } = useAuth(); const navigate = useNavigate(); const [mode, setMode] = useState('daily'); const [staff, setStaff] = useState([]); const [person, setPerson] = useState(''); const [start, setStart] = useState(''); const [end, setEnd] = useState(''); const [data, setData] = useState(null); const [error, setError] = useState(''); const [loading, setLoading] = useState(false);
  useEffect(() => { Promise.all([axios.get(`${API}/staff`, { headers: getAuthHeaders(), params: { page_size: 100 } }), axios.get(`${API}/attendance`, { headers: getAuthHeaders(), params: { page_size: 1 } })]).then(([s, a]) => { setStaff(s.data.staff); const day = a.data.date || a.data.summary?.date; if (day) { setStart(day); setEnd(day); } }).catch(e => setError(apiError(e))); }, [getAuthHeaders]);
  const load = useCallback(async () => { if (!start || (mode === 'period' && (!person || !end))) { setData(null); return; } setLoading(true); setError(''); try { const r = await axios.get(`${API}/workforce/report`, { headers: getAuthHeaders(), params: { start_date: start, end_date: mode === 'daily' ? start : end, staff_id: mode === 'period' ? person : undefined } }); setData(r.data); } catch (e) { setData(null); setError(apiError(e)); } finally { setLoading(false); } }, [getAuthHeaders, start, end, person, mode]);
  useEffect(() => { load(); }, [load]);
  const time = value => value ? new Intl.DateTimeFormat('en-IN', { timeZone: data.shop_timezone, hour: '2-digit', minute: '2-digit' }).format(new Date(value)) : '—';
  return <main className="min-h-screen bg-slate-50 p-4 sm:p-6" data-testid="owner-attendance-page"><div className="max-w-6xl mx-auto space-y-6"><header className="flex items-center gap-3"><Button size="icon" variant="ghost" aria-label="Back" data-testid="boss-back" onClick={back}><ArrowLeft size={20} /></Button><h1 className="text-2xl font-heading font-bold flex-1">Staff attendance</h1><Button variant="outline" size="icon" aria-label="Refresh" disabled={loading} data-testid="boss-refresh" onClick={load}><RefreshCw size={18} /></Button></header>
    <OwnerLeaveRequests />
    <div className="flex gap-2"><Button variant={mode === 'daily' ? 'default' : 'outline'} data-testid="boss-daily-view" onClick={() => setMode('daily')}>Daily View</Button><Button variant={mode === 'period' ? 'default' : 'outline'} data-testid="boss-period-view" onClick={() => setMode('period')}>Period View</Button></div>
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4"><label className="text-sm space-y-2"><span>{mode === 'daily' ? 'Date' : 'From'}</span><Input data-testid="boss-start-date" type="date" value={start} onChange={e => setStart(e.target.value)} /></label>{mode === 'period' && <><label className="text-sm space-y-2"><span>To</span><Input data-testid="boss-end-date" type="date" value={end} onChange={e => setEnd(e.target.value)} /></label><label className="text-sm space-y-2"><span>Staff member</span><select data-testid="boss-staff-select" className="block w-full min-w-0 border rounded-md p-2 bg-white" value={person} onChange={e => setPerson(e.target.value)}><option value="">Select staff</option>{staff.map(s => <option key={s.staff_id} value={s.staff_id}>{s.staff_name}{s.status !== 'active' ? ' (past staff)' : ''}</option>)}</select></label></>}</div>
    {error && <p className="text-red-700" role="alert" data-testid="boss-report-error">{error}</p>}
    {loading && <p data-testid="boss-report-loading">Loading…</p>}
    {data && <><div className="grid grid-cols-2 gap-6 border-y py-5"><div><p className="text-xs text-slate-500">Total hours</p><p className="text-2xl font-semibold" data-testid="boss-total-hours">{hours(data.summary.total_minutes)}</p></div><div><p className="text-xs text-slate-500">Tasks done</p><p className="text-2xl font-semibold" data-testid="boss-total-tasks">{data.summary.tasks_done} / {data.summary.tasks_total}</p></div></div>
      <div role="table" aria-label="Staff attendance" data-testid="boss-attendance-table"><div className="boss-row boss-header" role="row">{[mode === 'daily' ? 'Staff' : 'Date', 'In', 'Out', 'Hours', 'Progress', 'Daily note'].map(text => <span key={text} role="columnheader">{text}</span>)}</div>{data.rows.map(row => <div className="boss-row" role="row" key={`${row.staff_id}-${row.date}`} data-testid={`boss-row-${row.staff_id}-${row.date}`}><div role="cell" data-label={mode === 'daily' ? 'Staff' : 'Date'} className="font-semibold">{mode === 'daily' ? row.staff_name : row.date}</div><div role="cell" data-label="In">{time(row.first_check_in)}</div><div role="cell" data-label="Out">{time(row.last_check_out)}</div><div role="cell" data-label="Hours">{hours(row.total_minutes)}</div><div role="cell" data-label="Progress"><div className="flex items-center gap-2"><ProgressRing value={row.progress} size={46} testId={`boss-progress-${row.staff_id}-${row.date}`} /><span className="text-xs">{row.tasks_done}/{row.tasks_total}</span></div></div><div role="cell" data-label="Daily note"><BossNoteEditor row={row} /></div></div>)}</div>{!data.rows.length && <p data-testid="boss-no-staff">No staff records for this date.</p>}
    </>}
  </div></main>;
}