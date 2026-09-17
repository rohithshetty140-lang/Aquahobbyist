import { useLocation, useNavigate } from 'react-router-dom';
import { Home, ListTodo, User, ArrowLeft, Fish } from 'lucide-react';
import RoleSwitcher from '@/components/RoleSwitcher';
import NotificationBell from '@/components/NotificationBell';
import { HomeShopControl } from '@/components/HomeShopControl';
import { StaffHome } from '@/components/staff/StaffHome';
import { StaffTasks } from '@/components/staff/StaffTasks';
import { StaffProfile } from '@/components/staff/StaffProfile';

export default function StaffTaskApp() {
  const { pathname } = useLocation(); const navigate = useNavigate();
  const tab = pathname.endsWith('/profile') ? 'profile' : pathname.endsWith('/tasks') || pathname.endsWith('/my-tasks') ? 'tasks' : 'home';
  return <main className="min-h-screen bg-slate-50 pb-28" data-testid="staff-app"><header className="border-b bg-white sticky top-0 z-40"><div className="max-w-xl mx-auto p-4 flex items-center justify-between gap-2"><div className="flex items-center gap-2">{tab !== 'home' ? <button aria-label="Staff Home" data-testid="staff-back-home" onClick={() => navigate('/staff')} className="w-10 h-10 grid place-items-center"><ArrowLeft size={20} /></button> : <Fish size={24} className="text-emerald-700" />}<span className="font-heading font-bold text-lg">Aquaworld</span></div><div className="flex items-center gap-2"><HomeShopControl /><RoleSwitcher /><NotificationBell /></div></div></header>
    <div className="max-w-xl mx-auto p-5 sm:p-6">{tab === 'home' ? <StaffHome /> : tab === 'tasks' ? <StaffTasks /> : <StaffProfile />}</div>
    <nav className="fixed bottom-0 left-0 right-0 bg-white border-t z-50 pb-[env(safe-area-inset-bottom)]"><div className="max-w-xl mx-auto grid grid-cols-3 py-2">{[['home', 'Home', Home, '/staff'], ['tasks', 'Tasks', ListTodo, '/staff/tasks'], ['profile', 'Profile', User, '/staff/profile']].map(([id, label, Icon, route]) => <button key={id} data-testid={`nav-${id}`} onClick={() => navigate(route)} className={`min-h-14 flex flex-col items-center justify-center gap-1 text-xs ${tab === id ? 'text-emerald-800 font-semibold' : 'text-slate-500'}`} aria-current={tab === id ? 'page' : undefined}><Icon size={24} />{label}</button>)}</div></nav>
  </main>;
}