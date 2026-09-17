import { useState, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Save } from 'lucide-react';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
export const BossNoteEditor = ({ row }) => {
  const { getAuthHeaders } = useAuth(); const [note, setNote] = useState(row.daily_note); const [saved, setSaved] = useState(row.daily_note); const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  useEffect(() => { setNote(row.daily_note); setSaved(row.daily_note); }, [row.daily_note]);
  const save = async () => { setBusy(true); setError(''); try { const r = await axios.put(`${process.env.REACT_APP_BACKEND_URL}/api/workforce/notes/${row.staff_id}/${row.date}`, { note }, { headers: getAuthHeaders() }); setSaved(r.data.note); } catch (e) { setError(apiError(e)); } finally { setBusy(false); } };
  const id = `${row.staff_id}-${row.date}`;
  return <div className="min-w-0"><div className="flex items-end gap-2"><Textarea aria-label={`Daily note for ${row.staff_name} ${row.date}`} data-testid={`boss-note-${id}`} value={note} onChange={e => setNote(e.target.value)} maxLength={2000} rows={2} className="min-h-16 text-sm" /><Button size="icon" variant="outline" aria-label="Save daily note" title="Save daily note" disabled={busy || note === saved} data-testid={`boss-note-save-${id}`} onClick={save}><Save size={17} /></Button></div>{error && <p className="text-xs text-red-700 mt-1" role="alert" data-testid={`boss-note-error-${id}`}>{error}</p>}</div>;
};