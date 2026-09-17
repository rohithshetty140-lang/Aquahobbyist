import { Button } from '@/components/ui/button';
import { UserRoundPlus, NotebookPen, ArrowUp, ArrowDown } from 'lucide-react';
import './work-table.css';

const columns = [
  ['Assign', null],
  ['Due', 'due'],
  ['Customer', 'customer'],
  ['Service / AMC / Setup', null],
  ['Order', 'order'],
  ['Payment Status', null],
  ['Status', 'status'],
  ['Notes', null]
];

const paymentTone = status => status === 'paid' ? 'text-emerald-700' : status === 'failed' ? 'text-red-700' : status === 'refunded' ? 'text-teal-700' : 'text-amber-800';
const statusLabel = status => status === 'pending_assignment' ? 'Unassigned' : status === 'not_completed' ? 'Action Required' : (status || '').replace(/_/g, ' ');

export const WorkTable = ({ items, onAssign, onWorkspace, onOrder, onHistory, sortBy, sortOrder, onSort }) => <div className="work-table" role="table" aria-label="Work table" data-testid="work-table">
  <div className="work-row work-head" role="row">{columns.map(([label, key]) => {
    const id = `work-column-${label.toLowerCase().replace(/[^a-z]+/g, '-')}`;
    return <div key={label} role="columnheader" data-testid={id}>{key
      ? <button className="flex items-center gap-1 font-semibold hover:text-sky-700" data-testid={`sort-${key}`} onClick={() => onSort(key)}>{label}{sortBy === key && (sortOrder === 'asc' ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}</button>
      : label}</div>;
  })}</div>
  {items.map(item => <div className="work-row" role="row" key={item.id} data-testid={`work-item-${item.id}`}>
    <div role="cell" data-label="Assign"><Button variant="outline" size="sm" className="max-w-full h-auto whitespace-normal text-left" data-testid={`assign-task-${item.id}`} disabled={['completed', 'closed', 'cancelled'].includes(item.status)} onClick={() => onAssign(item)}><UserRoundPlus size={14} className="mr-1 shrink-0" />{item.staff_assignments?.[0]?.staff_name || 'Assign'}</Button></div>
    <div role="cell" data-label="Due" data-testid={`task-due-${item.id}`}>{item.schedule_date || 'Unscheduled'}<span className="block text-xs text-slate-500">{item.time_slot}</span></div>
    <div role="cell" data-label="Customer"><button className="text-sky-700 text-left hover:underline" data-testid={`task-customer-${item.id}`} onClick={() => onWorkspace(item)}>{item.customer_name || 'Customer'}</button></div>
    <div role="cell" data-label="Service / AMC / Setup" data-testid={`task-service-${item.id}`}>{item.service_label || '—'}</div>
    <div role="cell" data-label="Order">{item.order_ids?.length
      ? <button className="text-sky-700 text-left hover:underline" data-testid={`task-order-${item.id}`} onClick={() => onOrder(item)}>{item.order_label || 'Order'}<span className="block text-xs text-slate-500 capitalize">{(item.order_status || '').replace(/_/g, ' ')}</span></button>
      : <span data-testid={`task-order-${item.id}`}>—</span>}</div>
    <div role="cell" data-label="Payment Status" data-testid={`task-payment-${item.id}`}>{item.payment_label ? <span className={paymentTone(item.payment_status)}>{item.payment_label}</span> : '—'}{item.payment_method && <span className="block text-xs text-slate-500 uppercase">{item.payment_method}</span>}</div>
    <div role="cell" data-label="Status"><button className="text-left hover:underline" data-testid={`task-status-${item.id}`} onClick={() => onHistory(item)}><span className="capitalize">{statusLabel(item.status)}</span>{item.completion_reason && <span className="block text-xs text-amber-800">{item.completion_reason.replace(/_/g, ' ')}</span>}</button></div>
    <div role="cell" data-label="Notes"><Button title="Customer workspace" aria-label="Open customer workspace" variant="ghost" size="icon" data-testid={`task-notes-${item.id}`} onClick={() => onWorkspace(item)}><NotebookPen size={17} /></Button></div>
  </div>)}
  {!items.length && <p className="py-10 text-center text-slate-500" data-testid="work-empty">No tasks for these filters.</p>}
</div>;
