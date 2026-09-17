import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { ArrowLeft, Plus, Pencil, Package } from 'lucide-react';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
const API = `${process.env.REACT_APP_BACKEND_URL}/api/admin/categories`;
export default function ProductCategoriesPage() {
  const { getAuthHeaders } = useAuth(); const navigate = useNavigate();
  const [items, setItems] = useState([]); const [form, setForm] = useState(null); const [error, setError] = useState(''); const [saving, setSaving] = useState(false);
  const load = async () => { try { const r = await axios.get(API, { headers: getAuthHeaders() }); setItems(r.data); } catch (e) { setError(apiError(e)); } };
  useEffect(() => { load(); }, [getAuthHeaders]);
  const save = async e => {
    e.preventDefault(); setSaving(true); setError('');
    try { await axios({ method: form.id ? 'put' : 'post', url: `${API}${form.id ? `/${form.id}` : ''}`, headers: getAuthHeaders(), data: { name: form.name, sort_order: Number(form.sort_order), is_active: form.is_active } }); setForm(null); await load(); }
    catch (e) { setError(apiError(e)); } finally { setSaving(false); }
  };
  return <main className="min-h-screen bg-slate-50 p-4 sm:p-8" data-testid="product-categories-page"><div className="max-w-4xl mx-auto space-y-6"><header className="flex flex-wrap gap-3 items-center"><Button size="icon" variant="ghost" aria-label="Back" data-testid="categories-back" onClick={() => navigate('/shop/business')}><ArrowLeft size={20} /></Button><h1 className="text-2xl font-heading font-bold flex-1">Product Categories</h1><Button data-testid="add-category-btn" onClick={() => { setForm({ name: '', sort_order: 0, is_active: true }); setError(''); }}><Plus size={17} className="mr-2" />Add category</Button></header>
    <Button variant="outline" data-testid="categories-view-products" onClick={() => navigate('/admin/products')}><Package size={17} className="mr-2" />View products</Button>
    {error && !form && <p role="alert" data-testid="categories-error" className="text-red-700">{error}</p>}
    <div className="divide-y border-y" data-testid="product-category-list">{items.map(item => <div key={item.id} className="flex gap-3 justify-between items-center py-5 min-w-0" data-testid={`category-row-${item.id}`}><div className="min-w-0"><h2 className="font-semibold break-words">{item.name}</h2><p className="text-sm text-slate-500" data-testid={`category-state-${item.id}`}>{item.is_active ? 'Active' : 'Inactive'} · Display order {item.sort_order}</p></div><Button size="icon" variant="outline" data-testid={`edit-category-${item.id}`} aria-label={`Edit ${item.name}`} onClick={() => { setForm(item); setError(''); }}><Pencil size={16} /></Button></div>)}</div>
    {!items.length && <p className="text-slate-500" data-testid="categories-empty">No categories yet.</p>}
    <Dialog open={Boolean(form)} onOpenChange={v => !v && !saving && setForm(null)}><DialogContent data-testid="category-dialog" className="w-[calc(100%-2rem)] max-w-md"><DialogHeader><DialogTitle>{form?.id ? 'Edit category' : 'New category'}</DialogTitle><DialogDescription>{form?.name || 'Category details'}</DialogDescription></DialogHeader>{form && <form className="space-y-4" onSubmit={save}><label className="block space-y-2 text-sm"><span>Category name</span><Input data-testid="category-name-input" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required minLength={2} maxLength={100} /></label><label className="block space-y-2 text-sm"><span>Display order</span><Input data-testid="category-order-input" type="number" min="0" step="1" required value={form.sort_order} onChange={e => setForm(f => ({ ...f, sort_order: e.target.value }))} /></label><label className="flex items-center justify-between">Active<Switch data-testid="category-active-switch" checked={form.is_active} onCheckedChange={v => setForm(f => ({ ...f, is_active: v }))} /></label>{error && <p role="alert" data-testid="category-save-error" className="text-red-700 text-sm">{error}</p>}<Button type="submit" data-testid="save-category-btn" disabled={saving}>{saving ? 'Saving…' : 'Save category'}</Button></form>}</DialogContent></Dialog>
  </div></main>;
}