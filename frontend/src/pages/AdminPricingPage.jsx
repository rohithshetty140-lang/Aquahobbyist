import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { ArrowLeft, Plus, Pencil, Save } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
import { useAppBack } from '@/hooks/useAppBack';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const sizes = ['small', 'medium', 'large'];
const blank = { name: '', description: '', service_key: '', category: 'maintenance', tank_size: '', unit: 'litre', price: '', pricing: Object.fromEntries(sizes.flatMap(s => [[`${s}_min`, 0], [`${s}_max`, 0]])), is_active: true };
const Field = ({ label, id, children }) => <div className="space-y-2 min-w-0"><label htmlFor={id} className="text-sm font-medium">{label}</label>{children}</div>;

export default function AdminPricingPage() {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const back = useAppBack();
  const [tab, setTab] = useState('services');
  const [data, setData] = useState({ services: [], 'extra-charges': [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [editing, setEditing] = useState(null);
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState(blank);
  const [legacy, setLegacy] = useState(false);
  const services = tab === 'services';
  const fetchData = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [s, c] = await Promise.all(['services', 'extra-charges'].map(path => axios.get(`${API}/admin/${path}`, { headers: getAuthHeaders() })));
      setData({ services: s.data, 'extra-charges': c.data });
    } catch (e) { setError(apiError(e, 'Unable to load pricing')); }
    finally { setLoading(false); }
  }, [getAuthHeaders]);
  useEffect(() => { fetchData(); }, [fetchData]);
  const edit = item => {
    setEditing(item); setError('');
    setForm({ ...blank, ...item, price: item?.price ?? '', pricing: { ...blank.pricing, ...item?.pricing } });
    setLegacy(Boolean(item?.pricing && item?.price == null)); setOpen(true);
  };
  const update = (key, value) => setForm(previous => ({ ...previous, [key]: value }));
  const save = async event => {
    event.preventDefault(); if (saving) return;
    setSaving(true); setError('');
    const price = services && legacy ? null : Number(form.price);
    const key = form.service_key || `${form.category}-${form.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`;
    const payload = services ? { ...form, service_key: key, price, pricing: Object.fromEntries(Object.entries(form.pricing).map(([k, v]) => [k, Number(v)])) } : { name: form.name, description: form.description, price, is_active: form.is_active };
    try {
      await axios({ method: editing ? 'put' : 'post', url: `${API}/admin/${tab}${editing ? `/${editing.id}` : ''}`, data: payload, headers: getAuthHeaders() });
      setOpen(false); toast.success('Saved successfully'); await fetchData();
    } catch (e) { setError(apiError(e)); }
    finally { setSaving(false); }
  };
  return <main className="min-h-screen bg-slate-50" data-testid="pricing-page">
    <header className="border-b bg-white"><div className="max-w-4xl mx-auto p-4 flex items-center gap-3">
      <Button size="icon" variant="ghost" aria-label="Back" data-testid="back-btn" onClick={back}><ArrowLeft size={20} /></Button>
      <h1 className="text-xl font-heading font-bold">Services & Pricing</h1>
    </div></header>
    <div className="max-w-4xl mx-auto p-4 sm:p-6 space-y-6">
      <div className="flex flex-wrap gap-2">{['services', 'extra-charges'].map(t => <Button key={t} variant={t === tab ? 'default' : 'outline'} data-testid={t === 'services' ? 'tab-services' : 'tab-extras'} onClick={() => { setTab(t); setError(''); }}>{t === 'services' ? 'Services' : 'Extra Charges'}</Button>)}</div>
      <div className="flex flex-wrap gap-3 items-center justify-between"><h2 className="text-lg font-semibold" data-testid="pricing-count">{services ? 'Services' : 'Extra charges'} · {data[tab].length}</h2><Button data-testid={services ? 'add-service-btn' : 'add-extra-btn'} onClick={() => edit(null)}><Plus size={16} className="mr-2" />{services ? 'Add Service' : 'Add Extra Charge'}</Button></div>
      {error && !open && <div role="alert" data-testid="pricing-load-error" className="text-red-700 p-3 border border-red-200 rounded-md">{error}<Button variant="ghost" data-testid="pricing-retry" onClick={fetchData}>Retry</Button></div>}
      {loading ? <p data-testid="pricing-loading">Loading…</p> : data[tab].length === 0 ? <p className="py-8 text-slate-500" data-testid="pricing-empty">No {services ? 'services' : 'extra charges'} configured.</p> : data[tab].map(item => <article key={item.id} className="bg-white border rounded-lg p-4 sm:p-5 min-w-0" data-testid={`${services ? 'service' : 'extra'}-item-${item.id}`}>
        <div className="flex items-start gap-3"><div className="flex-1 min-w-0"><h3 className="font-semibold break-words" data-testid={`pricing-name-${item.id}`}>{item.name}</h3><p className="text-sm text-slate-500 mt-1 break-words">{item.description}</p><p className="text-xs mt-2" data-testid={`pricing-status-${item.id}`}>{item.is_active ? 'Active' : 'Inactive'}</p></div><Button size="icon" variant="outline" title="Edit" aria-label={`Edit ${item.name}`} data-testid={`edit-${services ? 'service' : 'extra'}-${item.id}-btn`} onClick={() => edit(item)}><Pencil size={16} /></Button></div>
        <div className="mt-4 border-t pt-3" data-testid={`pricing-value-${item.id}`}>{item.price != null ? <p className="font-semibold text-emerald-700">₹{Number(item.price).toLocaleString('en-IN')} {services && item.tank_size ? <span className="text-sm font-normal text-slate-600">· {item.tank_size} {item.unit}</span> : ''}</p> : <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">{sizes.map(size => <p className="text-sm" key={size}><span className="capitalize text-slate-500">{size} </span>₹{item.pricing?.[`${size}_min`] ?? 0} – ₹{item.pricing?.[`${size}_max`] ?? 0}</p>)}</div>}</div>
      </article>)}
    </div>
    <Dialog open={open} onOpenChange={value => !saving && setOpen(value)}><DialogContent className="w-[calc(100%-2rem)] max-w-lg max-h-[90dvh] overflow-y-auto" data-testid="pricing-editor"><DialogHeader><DialogTitle>{editing ? 'Edit' : 'Add'} {services ? 'Service' : 'Extra Charge'}</DialogTitle><DialogDescription>{editing?.name || (services ? 'Service details' : 'Charge details')}</DialogDescription></DialogHeader>
      <form onSubmit={save} className="space-y-4">
        <Field label="Name" id="pricing-name"><Input id="pricing-name" data-testid={services ? 'service-name-input' : 'extra-name-input'} value={form.name} required maxLength={150} onChange={e => update('name', e.target.value)} /></Field>
        <Field label="Description" id="pricing-description"><Textarea id="pricing-description" data-testid={services ? 'service-description-input' : 'extra-description-input'} value={form.description} maxLength={2000} onChange={e => update('description', e.target.value)} /></Field>
        {services && <><div className="grid grid-cols-2 gap-3"><Field label="Category" id="service-category"><select id="service-category" data-testid="service-category-input" className="border p-2 rounded-md w-full bg-white" value={form.category} onChange={e => update('category', e.target.value)}><option value="setup">Setup</option><option value="maintenance">Maintenance</option></select></Field><Field label="Unit" id="service-unit"><select id="service-unit" data-testid="service-unit-input" className="border p-2 rounded-md w-full bg-white" value={form.unit} onChange={e => update('unit', e.target.value)}><option value="litre">Litre</option><option value="gallon">Gallon</option></select></Field></div>
          <Field label="Tank size" id="service-size"><Input id="service-size" data-testid="service-tank-size-input" value={form.tank_size} required={!legacy} onChange={e => update('tank_size', e.target.value)} placeholder="e.g. 100–200" /></Field>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" data-testid="service-range-pricing" checked={legacy} onChange={e => setLegacy(e.target.checked)} />Tank-size price ranges</label>
        </>}
        {services && legacy ? sizes.map(size => <div key={size}><p className="capitalize text-sm mb-1">{size}</p><div className="grid grid-cols-2 gap-3">{['min', 'max'].map(bound => <Input key={bound} aria-label={`${size} ${bound}`} type="number" min="0" step="0.01" required data-testid={`${size}-${bound}-input`} value={form.pricing[`${size}_${bound}`]} onChange={e => update('pricing', { ...form.pricing, [`${size}_${bound}`]: e.target.value })} />)}</div></div>) : <Field label="Price (₹)" id="pricing-price"><Input id="pricing-price" type="number" min="0" step="0.01" required data-testid={services ? 'service-price-input' : 'extra-price-input'} value={form.price} onChange={e => update('price', e.target.value)} /></Field>}
        <div className="flex justify-between items-center"><label htmlFor="pricing-active">Active</label><Switch id="pricing-active" data-testid={services ? 'service-active-switch' : 'extra-active-switch'} checked={form.is_active} onCheckedChange={value => update('is_active', value)} /></div>
        {error && <p role="alert" className="text-red-700 text-sm" data-testid="pricing-save-error">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2 pt-2"><Button type="button" variant="outline" data-testid="pricing-cancel" disabled={saving} onClick={() => setOpen(false)}>Cancel</Button><Button type="submit" data-testid={services ? 'save-service-btn' : 'save-extra-btn'} disabled={saving}><Save size={16} className="mr-2" />{saving ? 'Saving…' : 'Save'}</Button></div>
      </form>
    </DialogContent></Dialog>
  </main>;
}