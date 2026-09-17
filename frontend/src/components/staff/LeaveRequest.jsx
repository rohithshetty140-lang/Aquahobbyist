import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { Stethoscope, User, CalendarDays } from 'lucide-react';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
const API = `${process.env.REACT_APP_BACKEND_URL}/api/workforce/my/leave`;
export const LeaveRequest = ({ today }) => {
  const { getAuthHeaders } = useAuth(); const [open, setOpen] = useState(false); const [date, setDate] = useState(today); const [reason, setReason] = useState(''); const [items, setItems] = useState([]); const [error, setError] = useState(''); const [saving, setSaving] = useState(false);
  const load = useCallback(() => axios.get(API, { headers: getAuthHeaders() }).then(r => setItems(r.data)).catch(e => setError(apiError(e))), [getAuthHeaders]);
  useEffect(() => { load(); }, [load]);
  const submit = async e => { e.preventDefault(); setSaving(true); setError(''); try { await axios.post(API, { date, reason }, { headers: getAuthHeaders() }); setOpen(false); setReason(''); await load(); } catch (e) { setError(apiError(e)); } finally { setSaving(false); } };
  return <section className="space-y-3"><Button variant="outline" className="w-full h-12" data-testid="request-leave-button" onClick={() => { setError(''); setOpen(true); }}><CalendarDays size={18} className="mr-2" />Request Leave</Button>{items.map(item => <p key={item.id} className="flex justify-between gap-2 text-sm border-b py-2" data-testid={`staff-leave-${item.id}`}><span>{item.date} · {item.reason}</span><span className="capitalize font-medium">{item.status}</span></p>)}
    <Dialog open={open} onOpenChange={value => !saving && setOpen(value)}><DialogContent className="w-[calc(100%-2rem)] max-w-md" data-testid="leave-request-dialog"><DialogHeader><DialogTitle>Request leave</DialogTitle><DialogDescription>Choose your day and reason.</DialogDescription></DialogHeader><form onSubmit={submit} className="space-y-4"><Input aria-label="Leave date" data-testid="leave-date-input" type="date" required min={today} value={date} onChange={e => setDate(e.target.value)} /><div className="grid grid-cols-3 gap-2">{[['sick', 'Sick', Stethoscope], ['personal', 'Personal', User], ['holiday', 'Holiday', CalendarDays]].map(([id, label, Icon]) => <Button key={id} type="button" variant={reason === id ? 'default' : 'outline'} className="h-20 flex-col gap-2 px-1" data-testid={`leave-reason-${id}`} onClick={() => setReason(id)}><Icon size={22} />{label}</Button>)}</div>{error && <p role="alert" data-testid="leave-request-error" className="text-red-700 text-sm">{error}</p>}<Button type="submit" className="w-full h-12" disabled={!reason || saving} data-testid="send-leave-request">{saving ? 'Sending…' : 'Send request'}</Button></form></DialogContent></Dialog>
  </section>;
};