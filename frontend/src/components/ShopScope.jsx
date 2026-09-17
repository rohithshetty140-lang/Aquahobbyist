import { useLocation, Navigate } from 'react-router-dom';
import { useShop } from '@/context/ShopContext';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { HomeShopControl } from '@/components/HomeShopControl';
import RoleSwitcher from '@/components/RoleSwitcher';
import { PendingInvitations } from '@/components/staff/PendingInvitations';

export const ShopScope = ({ children }) => {
  const { user } = useAuth(); const { pathname } = useLocation();
  const { loading, error, refreshShops, mode, currentShopId, availableShops, switchShop } = useShop();
  if (!user) return children;
  if (loading) return <p className="p-8 text-center" data-testid="shop-context-loading">Loading your shops…</p>;
  if (error) return <div role="alert" className="p-8" data-testid="shop-context-error">{error}<Button data-testid="retry-shop-context" onClick={refreshShops}>Retry</Button></div>;
  const scoped = mode === 'owner' || mode === 'staff';
  const permitted = mode === 'owner' ? user.roles?.some(r => ['shop_admin', 'super_admin'].includes(r)) : user.roles?.some(r => ['employee', 'shop_admin', 'super_admin'].includes(r));
  if (!scoped || !permitted || currentShopId || pathname === '/staff/profile') return children;
  const home = mode === 'staff' ? '/staff' : '/shop';
  if (pathname !== home) return <Navigate to={home} replace />;
  return <main className="min-h-screen bg-slate-50 p-5"><div className="max-w-3xl mx-auto space-y-6"><header className="flex items-center justify-between gap-2"><h1 className="text-xl font-bold">Aquaworld Nature Gallery</h1><div className="flex gap-2"><HomeShopControl /><RoleSwitcher /></div></header><PendingInvitations />
    {availableShops?.length > 0 ? <section className="space-y-3" data-testid="shop-picker">
      <p className="text-slate-600">Choose the shop you want to work in.</p>
      {availableShops.map(shop => <button key={shop.id} data-testid={`pick-shop-${shop.id}`} onClick={() => switchShop(shop.id)} className="w-full text-left bg-white border rounded-lg px-4 py-4 hover:border-sky-500 transition-colors">
        <span className="font-medium">{shop.name}</span>
      </button>)}
    </section>
      : <p data-testid="shop-selection-required" className="text-slate-600">{mode === 'staff' ? 'No active shop. Accept a shop invitation to begin.' : 'No shop is linked to your account yet.'}</p>}
  </div></main>;
};