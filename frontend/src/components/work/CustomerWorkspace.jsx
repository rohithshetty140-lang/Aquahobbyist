import { useEffect, useState } from 'react';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Save } from 'lucide-react';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
import { toast } from 'sonner';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
export const CustomerWorkspace = ({ isOpen, onClose, workItem, getAuthHeaders, shopId }) => {
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [tank, setTank] = useState(null);
  const [note, setNote] = useState('');
  const [original, setOriginal] = useState('');
  const [error, setError] = useState('');
  const [history, setHistory] = useState([]);
  useEffect(() => {
    setHistory([]);
    if (!isOpen || !workItem?.customer_id) return;
    axios.get(`${API}/work-items`, { headers: { ...getAuthHeaders(), 'X-Shop-Id': shopId }, params: { customer_id: workItem.customer_id, page_size: 20, sort_by: 'due', sort_order: 'desc' } })
      .then(r => setHistory((r.data.items || []).filter(entry => !workItem.tank_id || entry.tank_id === workItem.tank_id)))
      .catch(() => setHistory([]));
  }, [isOpen, workItem?.customer_id, workItem?.tank_id, shopId, getAuthHeaders]);
  useEffect(() => {
    setTank(null); setNote(''); setOriginal(''); setError('');
    if (!isOpen || !workItem?.tank_id) { setLoading(false); return; }
    const controller = new AbortController(); setLoading(true);
    const options = { headers: { ...getAuthHeaders(), 'X-Shop-Id': shopId }, signal: controller.signal };
    Promise.all([axios.get(`${API}/tanks/${workItem.tank_id}`, options), axios.get(`${API}/tanks/${workItem.tank_id}/shop-notes`, options)])
      .then(([t, n]) => { setTank(t.data); setNote(n.data.shop_note || ''); setOriginal(n.data.shop_note || ''); })
      .catch(e => { if (!axios.isCancel(e)) setError(apiError(e, 'Unable to load tank details')); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [isOpen, workItem?.tank_id, shopId, getAuthHeaders]);
  const save = async () => {
    setSaving(true); setError('');
    try {
      const result = await axios.put(`${API}/tanks/${workItem.tank_id}/shop-notes`, { shop_note: note }, { headers: { ...getAuthHeaders(), 'X-Shop-Id': shopId } });
      setOriginal(result.data.shop_note); toast.success('Shop note saved');
    } catch (e) { setError(apiError(e)); } finally { setSaving(false); }
  };
  const image = tank?.image_url || tank?.photo_url;
  const imageUrl = image?.startsWith('/api/') ? `${process.env.REACT_APP_BACKEND_URL}${image}` : image;
  return <Sheet open={isOpen} onOpenChange={value => !value && onClose()}><SheetContent className="w-full sm:max-w-md overflow-y-auto" data-testid="customer-workspace"><SheetHeader><SheetTitle>Customer Workspace</SheetTitle><SheetDescription data-testid="customer-name">{workItem?.customer_name}</SheetDescription></SheetHeader>
    {loading ? <p className="py-8" data-testid="workspace-loading">Loading…</p> : <div className="py-6 space-y-6 min-w-0">
      {error && <p role="alert" className="text-red-700 text-sm" data-testid="workspace-error">{error}</p>}
      {!workItem?.tank_id && <p data-testid="workspace-no-tank" className="text-sm text-slate-500">No tank linked to this task.</p>}
      {tank && <>
        <section data-testid="tank-details" className="space-y-3 min-w-0">
          {imageUrl && <img src={imageUrl} alt={tank.name} className="w-full aspect-[4/3] object-contain bg-slate-100 rounded-lg" data-testid="tank-photo" />}
          <h2 className="font-semibold break-words" data-testid="tank-name">{tank.name}</h2>
          <p className="text-sm break-words" data-testid="tank-size">{tank.size || (tank.size_liters ? `${tank.size_liters} L` : 'Size not provided')}</p>
          {tank.tank_type && <p className="text-sm break-words" data-testid="tank-type">{tank.tank_type}</p>}
          {(tank.livestock || tank.fish) && <p className="text-sm break-words" data-testid="tank-livestock">{tank.livestock || tank.fish}</p>}
        </section>
        <section><h2 className="font-semibold text-sm mb-2">Customer Note · Read only</h2><p className="text-sm whitespace-pre-wrap break-words text-slate-600" data-testid="customer-note">{tank.notes || tank.customer_note || 'No customer note'}</p></section>
        <section className="space-y-3"><label htmlFor="shop-note" className="font-semibold text-sm">Shop Note</label><Textarea id="shop-note" data-testid="shop-note-input" value={note} maxLength={5000} onChange={e => setNote(e.target.value)} className="min-h-28" /><Button data-testid="save-shop-note-btn" className="w-full" disabled={saving || note === original} onClick={save}><Save size={16} className="mr-2" />{saving ? 'Saving…' : 'Save Shop Note'}</Button></section>
      </>}
      <section data-testid="service-history">
        <h2 className="font-semibold text-sm mb-2">Service history</h2>
        {history.length === 0 ? <p className="text-sm text-slate-500" data-testid="service-history-empty">No earlier visits recorded.</p>
          : <ul className="space-y-2">{history.map(entry => <li key={entry.id} className="text-sm border-l-2 border-sky-200 pl-3" data-testid={`history-item-${entry.id}`}>
            <p className="font-medium">{entry.schedule_date || 'Unscheduled'} · <span className="capitalize">{entry.status === 'not_completed' ? 'Action Required' : (entry.status || '').replace(/_/g, ' ')}</span></p>
            <p className="text-xs text-slate-500">{entry.service_label || entry.order_label || 'Task'}{entry.staff_assignments?.[0]?.staff_name ? ` · ${entry.staff_assignments[0].staff_name}` : ''}</p>
          </li>)}</ul>}
      </section>
    </div>}
  </SheetContent></Sheet>;
};
export default CustomerWorkspace;