import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import CommonHeader from '@/components/CommonHeader';
import { CustomerWorkspace } from '@/components/work/CustomerWorkspace';
import { WorkTable } from '@/components/work/WorkTable';
import { ManualAssignment } from '@/components/work/ManualAssignment';
import { OrderStatusDialog } from '@/components/work/OrderStatusDialog';
import { StatusHistoryDialog } from '@/components/work/StatusHistoryDialog';
import { PendingInvitations } from '@/components/staff/PendingInvitations';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { RefreshCw, ChevronLeft, ChevronRight } from 'lucide-react';
import axios from 'axios';
import { apiError } from '@/lib/apiError';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const statuses = [['', 'All statuses'], ['pending_assignment', 'Unassigned'], ['assigned', 'Assigned'], ['in_progress', 'In Progress'], ['completed', 'Completed'], ['not_completed', 'Not Completed'], ['cancelled', 'Cancelled']];
const summary = [['total', 'Total'], ['pending', 'Pending'], ['in_progress', 'In Progress'], ['completed', 'Completed']];

export default function ShopDashboard() {
  const { getAuthHeaders } = useAuth();
  const { currentShopId } = useShop();
  const [data, setData] = useState({ items: [], total: 0, total_pages: 1, counts: { total: 0, pending: 0, in_progress: 0, completed: 0 } });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('');
  const [date, setDate] = useState('');
  const [scope, setScope] = useState('overall');
  const [sort, setSort] = useState({ by: 'due', order: 'asc' });
  const [page, setPage] = useState(1);
  const [assignment, setAssignment] = useState(null);
  const [orderItem, setOrderItem] = useState(null);
  const [historyItem, setHistoryItem] = useState(null);
  const [workspace, setWorkspace] = useState(null);
  useEffect(() => { const timer = setTimeout(() => { setQuery(search); setPage(1); }, 300); return () => clearTimeout(timer); }, [search]);
  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const result = await axios.get(`${API}/work-items`, { headers: getAuthHeaders(), params: { page, page_size: 20, search: query || undefined, status: status || undefined, date: scope === 'today' ? undefined : (date || undefined), scope, sort_by: sort.by, sort_order: sort.order } });
      setData(result.data);
    } catch (e) { setError(apiError(e, 'Unable to load work')); }
    finally { setLoading(false); }
  }, [getAuthHeaders, page, query, status, date, scope, sort]);
  useEffect(() => { load(); }, [load]);
  const onSort = key => { setSort(prev => ({ by: key, order: prev.by === key && prev.order === 'asc' ? 'desc' : 'asc' })); setPage(1); };
  const counts = data.counts || {};
  return <main className="min-h-screen bg-slate-50" data-testid="shop-dashboard">
    <CommonHeader title="Shop Work" />
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
      <PendingInvitations />
      <div className="flex flex-wrap gap-3 justify-between items-center">
        <h1 className="text-2xl font-heading font-bold">Work table</h1>
        <div className="inline-flex rounded-full bg-white border p-1" role="group" aria-label="Work scope">
          {[['overall', 'Overall'], ['today', 'Today']].map(([value, label]) => <button key={value} data-testid={`scope-${value}`} onClick={() => { setScope(value); setPage(1); }} className={`px-4 py-1.5 text-sm rounded-full transition-colors ${scope === value ? 'bg-sky-700 text-white' : 'text-slate-600 hover:text-sky-700'}`}>{label}</button>)}
        </div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3" data-testid="work-summary">
        {summary.map(([key, label]) => <div key={key} className="bg-white border rounded-xl px-4 py-3">
          <p className="text-xs text-slate-500">{label}</p>
          <p className="text-xl font-bold" data-testid={`count-${key}`}>{counts[key] ?? 0}</p>
        </div>)}
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-[minmax(0,1fr)_180px_180px_auto] gap-3">
        <Input aria-label="Search tasks" data-testid="work-search-input" placeholder="Search order or customer" value={search} onChange={e => setSearch(e.target.value)} />
        <select aria-label="Status" data-testid="work-status-filter" value={status} onChange={e => { setStatus(e.target.value); setPage(1); }} className="border rounded-md px-3 py-2 bg-white text-sm">{statuses.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
        <Input aria-label="Due date" data-testid="work-date-filter" type="date" value={date} disabled={scope === 'today'} onChange={e => { setDate(e.target.value); setPage(1); }} />
        <Button variant="outline" title="Refresh" aria-label="Refresh work" data-testid="refresh-btn" onClick={load} disabled={loading}><RefreshCw size={17} /></Button>
      </div>
      {error && <p role="alert" className="p-4 text-red-700 bg-red-50 rounded-md" data-testid="work-load-error">{error}</p>}
      <p className="text-sm text-slate-500" data-testid="work-total">{loading ? 'Loading work…' : `${data.total} tasks`}</p>
      {!error && <WorkTable items={data.items} onAssign={setAssignment} onWorkspace={setWorkspace} onOrder={setOrderItem} onHistory={setHistoryItem} sortBy={sort.by} sortOrder={sort.order} onSort={onSort} />}
      {data.total_pages > 1 && <div className="flex flex-wrap justify-between items-center gap-3"><p className="text-sm" data-testid="work-page-number">Page {page} of {data.total_pages}</p><div className="flex gap-2"><Button variant="outline" data-testid="work-previous" disabled={page === 1} onClick={() => setPage(p => p - 1)}><ChevronLeft size={16} />Previous</Button><Button variant="outline" data-testid="work-next" disabled={page >= data.total_pages} onClick={() => setPage(p => p + 1)}>Next<ChevronRight size={16} /></Button></div></div>}
    </div>
    {assignment && <ManualAssignment item={assignment} onClose={() => setAssignment(null)} onSaved={() => { setAssignment(null); load(); }} />}
    {orderItem && <OrderStatusDialog order={{ id: orderItem.order_ids[0], order_number: orderItem.order_label?.replace('#', ''), order_status: orderItem.order_status, payment_status: orderItem.payment_status, payment_method: orderItem.payment_method }} shopId={currentShopId} getAuthHeaders={getAuthHeaders} onClose={() => setOrderItem(null)} onSaved={() => { setOrderItem(null); load(); }} />}
    <CustomerWorkspace isOpen={Boolean(workspace)} onClose={() => setWorkspace(null)} workItem={workspace} shopId={currentShopId} getAuthHeaders={getAuthHeaders} />
    {historyItem && <StatusHistoryDialog item={historyItem} shopId={currentShopId} getAuthHeaders={getAuthHeaders} onClose={() => setHistoryItem(null)} />}
  </main>;
}
