import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { MapPin, Play, Check, RotateCcw, Fish } from 'lucide-react';
import { TaskStatusDialog } from './TaskStatusDialog';
import { OrderStatusDialog } from '@/components/work/OrderStatusDialog';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const MAPS_SEARCH = process.env.REACT_APP_MAPS_SEARCH_URL;
export const StaffTasks = () => {
  const { getAuthHeaders } = useAuth(); const [bucket, setBucket] = useState('assigned'); const [page, setPage] = useState(1); const [data, setData] = useState({ items: [], total_pages: 1 }); const [error, setError] = useState(''); const [busy, setBusy] = useState(false); const [selected, setSelected] = useState(null); const [order, setOrder] = useState(null);
  const load = useCallback(async () => { try { const r = await axios.get(`${API}/workforce/my/tasks`, { headers: getAuthHeaders(), params: { bucket, page } }); setData(r.data); setError(''); } catch (e) { setError(apiError(e)); } }, [getAuthHeaders, bucket, page]);
  useEffect(() => { load(); }, [load]);
  const update = async (task, status, reason) => { setBusy(true); setError(''); try { await axios.patch(`${API}/staff/my/tasks/${task.id}/status`, { status, ...(reason ? { completion_reason: reason } : {}) }, { headers: getAuthHeaders() }); setSelected(null); const next = status === 'completed' || status === 'not_completed' ? 'completed' : status; if (next === bucket && page === 1) await load(); else { setBucket(next); setPage(1); } } catch (e) { setError(apiError(e)); } finally { setBusy(false); } };
  return <div className="space-y-5" data-testid="staff-tasks"><h1 className="text-2xl font-heading font-bold">Your tasks</h1><div className="grid grid-cols-3 gap-2">{[['assigned', 'Assigned'], ['in_progress', 'In Progress'], ['completed', 'Completed']].map(([id, label]) => <Button key={id} data-testid={`staff-tab-${id}`} variant={bucket === id ? 'default' : 'outline'} className="h-14 whitespace-normal px-2 text-sm" onClick={() => { setBucket(id); setPage(1); }}>{label}</Button>)}</div>
    {error && !selected && <p role="alert" className="text-red-700 text-sm" data-testid="staff-tasks-error">{error}</p>}
    {data.items.map(task => { const photo = task.tank?.image_url || task.tank?.photo_url; return <article className="border rounded-lg bg-white overflow-hidden" key={task.id} data-testid={`staff-task-${task.id}`}>
      {photo ? <img src={photo.startsWith('/api/') ? `${process.env.REACT_APP_BACKEND_URL}${photo}` : photo} alt={task.tank?.name || 'Customer aquarium'} className="w-full aspect-[4/3] object-contain bg-slate-100" data-testid={`staff-task-photo-${task.id}`} /> : <div className="py-6 flex justify-center text-slate-400" data-testid={`staff-task-no-photo-${task.id}`}><Fish size={36} /></div>}
      <div className="p-4 space-y-4"><div className="flex items-start justify-between gap-3"><div className="min-w-0"><h2 className="font-semibold break-words" data-testid={`staff-task-customer-${task.id}`}>{task.customer_name}</h2><p className="text-sm text-slate-600 whitespace-pre-wrap break-words mt-1" data-testid={`staff-task-address-${task.id}`}>{task.address || 'Address not available'}</p></div>{task.address && <a data-testid={`staff-task-map-${task.id}`} href={`${MAPS_SEARCH}?api=1&query=${encodeURIComponent(task.address)}`} target="_blank" rel="noopener noreferrer" aria-label="Open Google Maps" title="Google Maps" className="w-12 h-12 grid place-items-center shrink-0 rounded-md border text-sky-700"><MapPin size={24} /></a>}</div>
      <p className="text-xs text-slate-500 break-words" data-testid={`staff-task-date-${task.id}`}>{task.schedule_date || 'Unscheduled'} · {task.service_label}</p>
      <div className="grid grid-cols-2 gap-4 border-y py-4"><section className="min-w-0"><h3 className="text-xs font-semibold text-emerald-800 mb-2">SHOP NOTE</h3><p className="text-sm whitespace-pre-wrap break-words" data-testid={`staff-shop-note-${task.id}`}>{task.shop_note || '—'}</p></section><section className="min-w-0"><h3 className="text-xs font-semibold text-sky-800 mb-2">CUSTOMER NOTE</h3><p className="text-sm whitespace-pre-wrap break-words" data-testid={`staff-customer-note-${task.id}`}>{task.customer_note || '—'}</p></section></div>
      {task.status === 'not_completed' && <p className="text-sm text-amber-800" data-testid={`staff-task-reason-${task.id}`}>Not Completed · {task.completion_reason?.replace(/_/g, ' ')}</p>}
      {task.order && <div className="flex items-center justify-between gap-3 rounded-md border px-3 py-3" data-testid={`staff-task-order-${task.id}`}>
        <div className="min-w-0"><p className="text-sm font-medium">Order #{task.order.order_number}</p><p className="text-xs text-slate-500 capitalize">{(task.order.order_status || '').replace(/_/g, ' ')} · Payment {task.order.payment_status === 'cod' ? 'COD due' : task.order.payment_status}</p></div>
        <Button variant="outline" size="sm" data-testid={`staff-update-order-${task.id}`} onClick={() => setOrder(task.order)}>Update</Button>
      </div>}
      {bucket === 'assigned' ? <Button disabled={busy} data-testid={`start-work-${task.id}`} className="w-full h-12 bg-sky-700 hover:bg-sky-800" onClick={() => update(task, 'in_progress')}><Play size={20} className="mr-2" />Start Work</Button> : <Button disabled={busy} data-testid={bucket === 'completed' ? `change-task-status-${task.id}` : `finish-work-${task.id}`} className="w-full h-12" variant={bucket === 'completed' ? 'outline' : 'default'} onClick={() => { setSelected(task); setError(''); }}>{bucket === 'completed' ? <RotateCcw size={20} className="mr-2" /> : <Check size={20} className="mr-2" />}{bucket === 'completed' ? 'Change Status' : 'Finish'}</Button>}
      </div></article>; })}
    {!data.items.length && <p className="py-6 text-center text-slate-500" data-testid="staff-tasks-empty">No tasks in this tab.</p>}
    {data.total_pages > 1 && <div className="flex justify-between gap-3"><Button variant="outline" data-testid="staff-tasks-prev" disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</Button><Button variant="outline" data-testid="staff-tasks-next" disabled={page === data.total_pages} onClick={() => setPage(p => p + 1)}>Next</Button></div>}
    {selected && <TaskStatusDialog task={selected} busy={busy} error={error} onClose={() => setSelected(null)} onSave={(status, reason) => update(selected, status, reason)} />}
    {order && <OrderStatusDialog order={order} getAuthHeaders={getAuthHeaders} onClose={() => setOrder(null)} onSaved={() => { setOrder(null); load(); }} />}
  </div>;
};