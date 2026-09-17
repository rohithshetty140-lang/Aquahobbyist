import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { ArrowLeft, Save, Upload } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const fields = [['name', 'Shop name', 150], ['business_phone', 'Business mobile', 10], ['address', 'Address', 500], ['city', 'City', 100], ['pincode', 'Postal code', 6], ['gst_number', 'GST number', 15], ['business_hours', 'Public opening hours', 250]];
export default function ShopInformationPage() {
  const { getAuthHeaders } = useAuth(); const { refreshShops } = useShop(); const navigate = useNavigate();
  const [form, setForm] = useState(null); const [error, setError] = useState(''); const [saving, setSaving] = useState(false); const [uploading, setUploading] = useState(false);
  const load = async () => { try { const r = await axios.get(`${API}/shop-info`, { headers: getAuthHeaders() }); setForm(r.data); } catch (e) { setError(apiError(e)); } };
  useEffect(() => { load(); }, [getAuthHeaders]);
  const save = async e => {
    e.preventDefault(); setSaving(true); setError('');
    try { const { id, timezone, ...data } = form; const r = await axios.put(`${API}/shop-info`, data, { headers: getAuthHeaders() }); setForm(r.data); await refreshShops(); toast.success('Shop information saved'); }
    catch (e) { setError(apiError(e)); } finally { setSaving(false); }
  };
  const upload = async e => {
    const file = e.target.files[0]; if (!file) return;
    if (!file.type.startsWith('image/') || file.size > 5 * 1024 * 1024) { setError('Choose an image up to 5 MB'); return; }
    setUploading(true); setError(''); const data = new FormData(); data.append('file', file);
    try { const r = await axios.post(`${API}/upload/image`, data, { headers: getAuthHeaders() }); setForm(f => ({ ...f, logo_url: r.data.url })); }
    catch (e) { setError(apiError(e)); } finally { setUploading(false); }
  };
  return <main className="bg-slate-50 min-h-screen p-4 sm:p-8" data-testid="shop-information-page"><div className="max-w-3xl mx-auto space-y-6"><header className="flex gap-3 items-center"><Button size="icon" variant="ghost" aria-label="Back to Business Hub" data-testid="shop-info-back" onClick={() => navigate('/shop/business')}><ArrowLeft size={20} /></Button><h1 className="text-2xl font-heading font-bold">Shop Information</h1></header>
    {error && <p role="alert" className="text-red-700 text-sm" data-testid="shop-info-error">{error}</p>}
    {!form ? <Button data-testid="shop-info-retry" variant="outline" onClick={load}>Load shop information</Button> : <form onSubmit={save} className="space-y-6">
      <div className="flex flex-wrap items-center gap-5">{form.logo_url && <img className="w-24 h-24 object-contain border rounded-lg" data-testid="shop-logo-preview" alt="Shop logo" src={form.logo_url.startsWith('/api/') ? `${process.env.REACT_APP_BACKEND_URL}${form.logo_url}` : form.logo_url} />}<label className="border rounded-md p-3 flex items-center gap-2 bg-white cursor-pointer"><Upload size={17} />{uploading ? 'Uploading…' : 'Shop logo'}<input aria-label="Upload shop logo" data-testid="shop-logo-upload" type="file" accept="image/*" onChange={upload} disabled={uploading} className="max-w-full text-xs w-40" /></label></div>
      <div className="grid sm:grid-cols-2 gap-5">{fields.map(([key, label, max]) => <label key={key} className={`text-sm space-y-2 min-w-0 ${['name', 'address', 'business_hours'].includes(key) ? 'sm:col-span-2' : ''}`}><span>{label}</span><Input data-testid={`shop-info-${key.replace(/_/g, '-')}`} value={form[key] || ''} required={key === 'name'} minLength={key === 'name' ? 2 : undefined} maxLength={max} onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))} /></label>)}</div>
      <label className="block space-y-2 text-sm"><span>Description</span><Textarea data-testid="shop-info-description" maxLength={2000} value={form.description || ''} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} /></label>
      <p className="text-sm text-slate-500" data-testid="shop-info-timezone">Timezone · {form.timezone}</p>
      <Button type="submit" data-testid="shop-info-save" disabled={saving || uploading}><Save size={17} className="mr-2" />{saving ? 'Saving…' : 'Save information'}</Button>
    </form>}
  </div></main>;
}