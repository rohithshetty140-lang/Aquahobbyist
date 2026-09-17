import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { apiError } from '@/lib/apiError';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const FLOW = [['pending', 'Pending'], ['confirmed', 'Confirmed'], ['packed', 'Packed'], ['out_for_delivery', 'Out for delivery'], ['delivered', 'Delivered'], ['cancelled', 'Cancelled']];

export const OrderStatusDialog = ({ order, shopId, getAuthHeaders, onClose, onSaved }) => {
  const headers = useCallback(() => ({ ...getAuthHeaders(), ...(shopId ? { 'X-Shop-Id': shopId } : {}) }), [getAuthHeaders, shopId]);
  const [detail, setDetail] = useState(order);
  const [status, setStatus] = useState(order.order_status || order.status || 'pending');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    axios.get(`${API}/admin/orders/${order.id}`, { headers: headers() })
      .then(r => { setDetail(r.data); setStatus(r.data.order_status || r.data.status); })
      .catch(e => setError(apiError(e, 'Unable to load this order')));
  }, [order.id, headers]);
  const act = async (call) => {
    setBusy(true); setError('');
    try { await call(); onSaved(); } catch (e) { setError(apiError(e, 'Unable to update this order')); } finally { setBusy(false); }
  };
  const current = detail.order_status || detail.status;
  const closed = ['delivered', 'cancelled'].includes(current);
  const canCollect = ['cod', 'upi'].includes(detail.payment_method) && detail.payment_status !== 'paid' && current !== 'cancelled';
  return <Dialog open onOpenChange={value => !value && !busy && onClose()}>
    <DialogContent className="w-[calc(100%-2rem)] max-w-md" data-testid="order-status-dialog">
      <DialogHeader>
        <DialogTitle>Order #{detail.order_number || detail.id?.slice(0, 6)}</DialogTitle>
        <DialogDescription data-testid="order-dialog-payment">₹{detail.total ?? ''} · Payment {detail.payment_status === 'cod' ? 'COD due' : detail.payment_status || 'pending'}{detail.payment_method ? ` · ${detail.payment_method.toUpperCase()}` : ''}</DialogDescription>
      </DialogHeader>
      <div className="space-y-4">
        <label className="block text-sm space-y-2">
          <span>Order status</span>
          <select data-testid="order-status-select" className="w-full border rounded-md p-3" value={status} disabled={closed} onChange={e => setStatus(e.target.value)}>
            {FLOW.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        {closed && <p className="text-sm text-amber-800" data-testid="order-closed-note">This order is closed and can no longer be changed.</p>}
        {error && <p role="alert" className="text-sm text-red-700" data-testid="order-status-error">{error}</p>}
        <Button className="w-full h-12" data-testid="order-status-save" disabled={busy || closed || status === current} onClick={() => act(() => axios.patch(`${API}/admin/orders/${order.id}`, { status }, { headers: headers() }))}>{busy ? 'Saving…' : 'Update order status'}</Button>
        {canCollect && <Button variant="outline" className="w-full h-12" data-testid="order-collect-payment" disabled={busy} onClick={() => act(() => axios.post(`${API}/admin/orders/${order.id}/collect-payment`, { amount_paise: detail.total_paise ?? Math.round((detail.total || 0) * 100), reference: '' }, { headers: headers() }))}>Mark payment received</Button>}
      </div>
    </DialogContent>
  </Dialog>;
};
