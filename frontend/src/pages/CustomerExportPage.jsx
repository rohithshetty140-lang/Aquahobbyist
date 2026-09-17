import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ArrowLeft, Download } from 'lucide-react';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
import { useAppBack } from '@/hooks/useAppBack';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
export default function CustomerExportPage() {
  const back = useAppBack();
  const { getAuthHeaders } = useAuth(); const navigate = useNavigate();
  const [data, setData] = useState({ items: [], total: 0, total_pages: 1 }); const [search, setSearch] = useState(''); const [query, setQuery] = useState(''); const [page, setPage] = useState(1); const [error, setError] = useState(''); const [exporting, setExporting] = useState(false);
  useEffect(() => { const t = setTimeout(() => { setQuery(search); setPage(1); }, 300); return () => clearTimeout(t); }, [search]);
  const load = useCallback(async () => { setError(''); try { const r = await axios.get(`${API}/shop-customers`, { headers: getAuthHeaders(), params: { search: query, page } }); setData(r.data); } catch (e) { setError(apiError(e)); } }, [getAuthHeaders, query, page]);
  useEffect(() => { load(); }, [load]);
  const download = async () => {
    setExporting(true); setError('');
    try { const r = await axios.get(`${API}/shop-customers/export`, { headers: getAuthHeaders(), params: { search: query }, responseType: 'blob' }); const url = URL.createObjectURL(r.data); const a = document.createElement('a'); a.href = url; a.download = 'aquaworld-customers.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (e) { setError('Unable to export customers. Please try again.'); } finally { setExporting(false); }
  };
  const date = value => value ? value.slice(0, 10) : '—';
  return <main className="min-h-screen bg-slate-50 p-4 sm:p-8" data-testid="customer-export-page"><div className="max-w-5xl mx-auto space-y-6"><header className="flex flex-wrap items-center gap-3"><Button size="icon" variant="ghost" aria-label="Back" data-testid="customer-export-back" onClick={back}><ArrowLeft size={20} /></Button><h1 className="text-2xl font-heading font-bold flex-1">Customers</h1><Button data-testid="export-customers-btn" onClick={download} disabled={exporting}><Download size={17} className="mr-2" />{exporting ? 'Exporting…' : 'Export CSV'}</Button></header>
    <Input data-testid="customer-export-search" aria-label="Search customers" placeholder="Search name or mobile number" value={search} onChange={e => setSearch(e.target.value)} />
    {error && <p role="alert" className="text-red-700" data-testid="customer-export-error">{error}</p>}<p className="text-sm text-slate-500" data-testid="customer-export-total">{data.total} customers</p>
    <div className="divide-y border-y">{data.items.map(item => <article key={item.id} data-testid={`export-customer-${item.id}`} className="py-5 space-y-4"><div className="flex flex-wrap justify-between gap-2"><h2 className="font-semibold break-words min-w-0">{item.name}</h2><span className="text-sm" data-testid={`customer-mobile-${item.id}`}>{item.phone}</span></div><dl className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 text-sm">{[['First recorded', date(item.joined_date)], ['Orders', item.orders], ['Services', item.services], ['AMC', item.amc], ['Last activity', date(item.last_activity)], ['Recorded billing', `₹${item.recorded_billing.toLocaleString('en-IN')}`]].map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-slate-500 text-xs">{label}</dt><dd className="mt-1 break-words" data-testid={`customer-${item.id}-${label.toLowerCase().replace(/ /g, '-')}`}>{value}</dd></div>)}</dl></article>)}</div>
    {!data.items.length && <p data-testid="customer-export-empty">No matching customers.</p>}{data.total_pages > 1 && <div className="flex gap-2"><Button data-testid="customers-previous" disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</Button><Button data-testid="customers-next" disabled={page === data.total_pages} onClick={() => setPage(p => p + 1)}>Next</Button></div>}
  </div></main>;
}