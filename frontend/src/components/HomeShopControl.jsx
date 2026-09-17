import { useLocation } from 'react-router-dom';
import { useShop } from '@/context/ShopContext';
import { Button } from '@/components/ui/button';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem } from '@/components/ui/dropdown-menu';
import { Store, Check } from 'lucide-react';
import { toast } from 'sonner';
import { apiError } from '@/lib/apiError';
export const HomeShopControl = () => {
  const { pathname } = useLocation(); const { mode, availableShops, currentShopId, switchShop } = useShop();
  if (!['/shop', '/staff'].includes(pathname) || !['owner', 'staff'].includes(mode) || !availableShops.length) return null;
  return <DropdownMenu><DropdownMenuTrigger asChild><Button variant="outline" size="sm" title="Switch shop" aria-label="Switch shop" data-testid="home-switch-shop"><Store size={17} /><span className="hidden sm:inline ml-2">Switch shop</span></Button></DropdownMenuTrigger><DropdownMenuContent align="end" className="max-w-[calc(100vw-2rem)]" data-testid="home-shop-menu">{availableShops.map(shop => <DropdownMenuItem key={shop.id} data-testid={`home-shop-${shop.id}`} className="max-w-72 whitespace-normal break-words" onClick={async () => { try { if (shop.id !== currentShopId) await switchShop(shop.id); } catch (e) { toast.error(apiError(e)); } }}>{shop.name}{shop.id === currentShopId && <Check size={15} className="ml-2 shrink-0" />}</DropdownMenuItem>)}</DropdownMenuContent></DropdownMenu>;
};