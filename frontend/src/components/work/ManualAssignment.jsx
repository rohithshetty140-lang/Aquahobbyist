import { useEffect, useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const ManualAssignment = ({ item, onClose, onSaved }) => {
  const { getAuthHeaders } = useAuth();
  const [staff, setStaff] = useState([]);
  const [selected, setSelected] = useState(item.staff_assignments?.[0]?.staff_id || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { axios.get(`${API}/staff`, { headers: getAuthHeaders(), params: { status: 'active', page_size: 100 } }).then(r => setStaff(r.data.staff || [])).catch(e => setError(apiError(e))); }, [getAuthHeaders]);
  const save = async () => {
    setSaving(true); setError('');
    try { await axios.post(`${API}/work-items/${item.id}/assign`, { staff_id: selected, version: item.version }, { headers: getAuthHeaders() }); onSaved(); }
    catch (e) { setError(apiError(e)); } finally { setSaving(false); }
  };
  return <Dialog open onOpenChange={value => !value && !saving && onClose()}><DialogContent className="w-[calc(100%-2rem)] max-w-md" data-testid="manual-assignment-dialog"><DialogHeader><DialogTitle>{item.staff_assignments?.length ? 'Reassign task' : 'Assign task'}</DialogTitle><DialogDescription>{item.work_item_number} · {item.customer_name}</DialogDescription></DialogHeader>
    <label htmlFor="primary-staff" className="text-sm font-medium">Primary staff</label><select id="primary-staff" data-testid="primary-staff-select" className="border rounded-md p-3 w-full min-w-0 bg-white" value={selected} onChange={e => setSelected(e.target.value)}><option value="" disabled>Select staff</option>{staff.map(s => <option key={s.staff_id} value={s.staff_id} data-testid={`primary-staff-${s.staff_id}`}>{s.staff_name || s.name}</option>)}</select>
    {error && <p role="alert" className="text-sm text-red-700" data-testid="assignment-error">{error}</p>}
    <Button data-testid="confirm-assignment" disabled={!selected || saving} onClick={save}>{saving ? 'Saving…' : 'Confirm assignment'}</Button>
  </DialogContent></Dialog>;
};