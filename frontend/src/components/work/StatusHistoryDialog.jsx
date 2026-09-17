import { useState, useEffect } from 'react';
import axios from 'axios';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { apiError } from '@/lib/apiError';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const label = entry => (entry.status || entry.action || 'update').replace(/_/g, ' ');

export const StatusHistoryDialog = ({ item, shopId, getAuthHeaders, onClose }) => {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    axios.get(`${API}/work-items/${item.id}/timeline`, { headers: { ...getAuthHeaders(), ...(shopId ? { 'X-Shop-Id': shopId } : {}) } })
      .then(r => setEvents(r.data.activity_log || []))
      .catch(e => setError(apiError(e, 'Unable to load history')));
  }, [item.id, shopId, getAuthHeaders]);
  return <Dialog open onOpenChange={value => !value && onClose()}>
    <DialogContent className="w-[calc(100%-2rem)] max-w-md" data-testid="status-history-dialog">
      <DialogHeader>
        <DialogTitle>Status history</DialogTitle>
        <DialogDescription>{item.work_item_number} · {item.customer_name}</DialogDescription>
      </DialogHeader>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      {!events && !error && <p className="text-sm text-slate-500">Loading…</p>}
      <ol className="space-y-3 max-h-80 overflow-y-auto">
        {events?.slice().reverse().map((entry, index) => <li key={index} className="border-l-2 border-sky-200 pl-3" data-testid={`history-entry-${index}`}>
          <p className="text-sm font-medium capitalize">{label(entry)}</p>
          <p className="text-xs text-slate-500">{entry.timestamp ? new Date(entry.timestamp).toLocaleString() : ''}{entry.user_name ? ` · ${entry.user_name}` : entry.user_id ? ` · ${entry.user_id.slice(0, 8)}` : ''}</p>
          {entry.reason && <p className="text-xs text-amber-800">{entry.reason.replace(/_/g, ' ')}</p>}
        </li>)}
        {events?.length === 0 && <li className="text-sm text-slate-500" data-testid="history-empty">No status changes recorded yet.</li>}
      </ol>
    </DialogContent>
  </Dialog>;
};
