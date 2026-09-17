import { useState, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Store, ChevronDown, LogOut } from 'lucide-react';
import { AttendanceCalendar } from './AttendanceCalendar';
import { LeaveRequest } from './LeaveRequest';
import { apiError } from '@/lib/apiError';
import axios from 'axios';
const API = `${process.env.REACT_APP_BACKEND_URL}/api/workforce`;
export const StaffProfile = () => {
  const { user, logout, getAuthHeaders } = useAuth(); const { currentShop } = useShop(); const navigate = useNavigate();
  const [history, setHistory] = useState([]); const [showHistory, setShowHistory] = useState(false); const [today, setToday] = useState(null); const [error, setError] = useState('');
  useEffect(() => { axios.get(`${API}/my/employment`, { headers: getAuthHeaders() }).then(r => setHistory(r.data)).catch(e => setError(apiError(e))); if (currentShop) axios.get(`${API}/my/home`, { headers: getAuthHeaders() }).then(r => setToday(r.data.date)).catch(e => setError(apiError(e))); }, [getAuthHeaders, currentShop]);
  const date = value => value ? value.slice(0, 10) : '—'; const logo = currentShop?.logo_url;
  return <div className="space-y-7" data-testid="staff-profile"><section><h1 className="text-2xl font-heading font-bold" data-testid="staff-profile-name">{user?.name}</h1><p className="text-sm text-slate-500 mt-1" data-testid="staff-profile-phone">{user?.phone}</p></section>
    <section className="border-y py-4"><button className="w-full flex items-center gap-3 text-left" data-testid="staff-employment-toggle" onClick={() => setShowHistory(v => !v)}>{logo ? <img src={logo.startsWith('/api/') ? `${process.env.REACT_APP_BACKEND_URL}${logo}` : logo} alt="Shop logo" className="w-14 h-14 object-contain" data-testid="staff-active-shop-logo" /> : <Store size={28} className="text-sky-700" />}<span className="flex-1 min-w-0"><span className="block text-xs text-slate-500">Active shop</span><span className="font-semibold break-words" data-testid="staff-active-shop-name">{currentShop?.name || 'No active shop'}</span></span><ChevronDown size={18} /></button>{showHistory && <ul className="mt-5 space-y-4" data-testid="staff-employment-history">{history.map(item => <li key={item.id} className="text-sm border-l-2 border-slate-200 pl-3"><p className="font-medium break-words">{item.shop?.name || 'Previous shop'}</p><p className="text-xs text-slate-500 mt-1">Joined {date(item.joined_at)} · {item.left_at ? `Left ${date(item.left_at)}` : 'Current'}</p></li>)}</ul>}</section>
    {error && <p role="alert" className="text-red-700 text-sm" data-testid="staff-profile-error">{error}</p>}
    {today && <><AttendanceCalendar today={today} /><LeaveRequest today={today} /></>}
    <Button variant="outline" className="w-full h-12 text-red-700" data-testid="staff-logout-button" onClick={() => { logout(); navigate('/login'); }}><LogOut size={18} className="mr-2" />Logout</Button>
  </div>;
};