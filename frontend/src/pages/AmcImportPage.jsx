import { useState } from 'react';
import axios from 'axios';
import { useAuth } from '@/context/AuthContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { apiError } from '@/lib/apiError';
import { Upload, FileDown } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AmcImportPage() {
  const { getAuthHeaders } = useAuth();
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const submit = async () => {
    if (!file) return;
    setBusy(true); setError(''); setResult(null);
    try {
      const body = new FormData();
      body.append('file', file);
      const response = await axios.post(`${API}/admin/amc/import`, body, { headers: { ...getAuthHeaders(), 'Content-Type': 'multipart/form-data' } });
      setResult(response.data);
    } catch (e) { setError(apiError(e, 'Import failed')); } finally { setBusy(false); }
  };

  const template = async () => {
    const response = await axios.get(`${API}/admin/amc/import/template`, { headers: getAuthHeaders(), responseType: 'blob' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(response.data);
    link.download = 'amc-import-template.csv';
    link.click();
    URL.revokeObjectURL(link.href);
  };

  return <main className="min-h-screen bg-slate-50" data-testid="amc-import-page">
    <CommonHeader title="Import AMC" showBack />
    <div className="max-w-2xl mx-auto p-5 sm:p-8 space-y-6">
      <div>
        <h1 className="font-heading text-2xl font-bold">Import AMC via Excel</h1>
        <p className="text-sm text-slate-500 mt-1">Upload your existing AMC contracts. Each row creates an active plan and schedules its visits.</p>
      </div>
      <div className="bg-white border rounded-xl p-5 space-y-4">
        <Button variant="outline" data-testid="amc-template-btn" onClick={template}><FileDown size={16} className="mr-2" />Download template</Button>
        <p className="text-xs text-slate-500">Columns: customer_phone, customer_name, plan_name, service_type, tank_size, start_date (YYYY-MM-DD), total_visits, pending_visits, visit_interval_days, notes</p>
        <p className="text-xs text-slate-500">Example: a contract agreed for 13 visits with only 5 still pending → total_visits 13, pending_visits 5. The 5 pending visits are scheduled from the start date and 8 count as already completed.</p>
        <input type="file" accept=".xlsx,.csv" data-testid="amc-file-input" onChange={e => { setFile(e.target.files?.[0] || null); setResult(null); }} className="block w-full text-sm" />
        <Button className="w-full h-12" data-testid="amc-import-btn" disabled={!file || busy} onClick={submit}><Upload size={16} className="mr-2" />{busy ? 'Importing…' : 'Import contracts'}</Button>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="amc-import-error">{error}</p>}
      </div>
      {result && <div className="bg-white border rounded-xl p-5 space-y-3" data-testid="amc-import-result">
        <p className="font-semibold">{result.imported} imported · {result.failed} failed</p>
        {result.created?.length > 0 && <ul className="text-sm text-slate-600 space-y-1">{result.created.map(entry => <li key={entry.amc_id}>{entry.customer_phone} · {entry.total_visits} agreed · {entry.pending_visits} pending · {entry.visits} visits scheduled</li>)}</ul>}
        {result.errors?.length > 0 && <ul className="text-sm text-amber-800 list-disc pl-5 space-y-1">{result.errors.map((message, index) => <li key={index}>{message}</li>)}</ul>}
      </div>}
    </div>
  </main>;
}
