import { useLocation, useNavigate } from 'react-router-dom';
import { useShop } from '@/context/ShopContext';
import { useAuth } from '@/context/AuthContext';
import { ClipboardList, CalendarCheck, Package, Ellipsis } from 'lucide-react';
export const OwnerFrame = ({ children }) => {
  const { mode } = useShop(); const { user } = useAuth(); const { pathname } = useLocation(); const navigate = useNavigate();
  const visible = user && mode === 'owner' && user.roles?.some(r => ['shop_admin', 'super_admin'].includes(r));
  const active = pathname === '/shop' ? 'work' : pathname === '/shop/attendance' ? 'attendance' : pathname.startsWith('/admin/products') || pathname.startsWith('/shop/categories') ? 'products' : 'more';
  const tabs = [['work', 'Shop Work', ClipboardList, '/shop'], ['attendance', 'Attendance', CalendarCheck, '/shop/attendance'], ['products', 'Products', Package, '/admin/products'], ['more', 'More', Ellipsis, '/shop/more']];
  return <><div className={visible ? 'pb-24' : ''}>{children}</div>{visible && <nav className="fixed bottom-0 inset-x-0 z-40 bg-white border-t border-slate-200 pb-[env(safe-area-inset-bottom)]" data-testid="owner-bottom-navigation"><div className="max-w-4xl mx-auto grid grid-cols-4 py-2">{tabs.map(([id, label, Icon, path]) => <button key={id} data-testid={`owner-tab-${id}`} aria-current={active === id ? 'page' : undefined} onClick={() => pathname !== path && navigate(path)} className={`min-h-14 flex flex-col items-center justify-center gap-1 text-[11px] sm:text-xs ${active === id ? 'text-emerald-800 font-semibold' : 'text-slate-500'}`}><Icon size={23} />{label}</button>)}</div></nav>}</>;
};