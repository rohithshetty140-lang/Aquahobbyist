import { createContext, useContext, useState, useEffect, useLayoutEffect, useCallback } from 'react';
import { useLocation } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from './AuthContext';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const ShopContext = createContext(null);
export const useShop = () => {
  const context = useContext(ShopContext);
  if (!context) throw new Error('useShop must be used within a ShopProvider');
  return context;
};

export const ShopProvider = ({ children }) => {
  const { user, token, getAuthHeaders } = useAuth();
  const { pathname } = useLocation();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [selection, setSelection] = useState({ owner: null, staff: null });
  const platformRoutes = ['/super-admin', '/admin/shops', '/admin/analytics', '/admin/users', '/admin/shop-requests', '/super-admin/settings'];
  const mode = platformRoutes.includes(pathname) ? 'platform' : pathname.startsWith('/staff') ? 'staff' : pathname === '/shop' || pathname.startsWith('/shop/') || pathname.startsWith('/admin') ? 'owner' : 'customer';
  const superAdmin = user?.roles?.includes('super_admin');
  const fetchShops = useCallback(async () => {
    if (!token || !user?.id) return;
    setError('');
    try {
      const [customer, memberships] = await Promise.all([
        axios.get(`${API}/customer/shops`, { headers: getAuthHeaders() }),
        axios.get(`${API}/shop-contexts`, { headers: getAuthHeaders() })
      ]);
      setData({ ...customer.data, ...memberships.data, identity: token });
    } catch (e) { setError('Unable to load your shops. Please retry.'); }
  }, [token, user?.id, getAuthHeaders]);
  useEffect(() => { setData(null); setSelection({ owner: null, staff: null }); fetchShops(); }, [fetchShops]);
  useEffect(() => {
    const refresh = () => { if (!document.hidden) fetchShops(); };
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', refresh);
    return () => { window.removeEventListener('focus', refresh); document.removeEventListener('visibilitychange', refresh); };
  }, [fetchShops]);

  const ready = data?.identity === token;
  const connectedShops = ready ? data.connected_shops || [] : [];
  const availableShops = !ready ? [] : mode === 'owner' ? data.owner_shops : mode === 'staff' ? data.staff_shops : connectedShops;
  const preferred = selection[mode] || data?.workspace_shops?.[mode];
  const currentShop = !ready || mode === 'platform' ? null : mode === 'customer' ? data.current_shop :
    availableShops.find(s => s.id === preferred) || (!superAdmin && availableShops.length === 1 ? availableShops[0] : null);
  const currentShopId = currentShop?.id || null;

  // Only add context to this application's API. Authentication and authorization remain unchanged.
  useLayoutEffect(() => {
    const interceptor = axios.interceptors.request.use(config => {
      if (currentShopId && config.url?.startsWith(`${API}/`) && !config.url.startsWith(`${API}/auth/`)) {
        config.headers = config.headers || {};
        if (!config.headers['X-Shop-Id']) config.headers['X-Shop-Id'] = currentShopId;
      }
      return config;
    });
    return () => axios.interceptors.request.eject(interceptor);
  }, [currentShopId]);

  const switchShop = async (id) => {
    if (mode === 'owner' || mode === 'staff') {
      if (!availableShops.some(s => s.id === id)) throw new Error('Shop not available');
      await axios.post(`${API}/shop-contexts/select`, { mode, shop_id: id }, { headers: getAuthHeaders() });
      setSelection(previous => ({ ...previous, [mode]: id }));
      return;
    }
    const result = await axios.post(`${API}/customer/shops/switch`, { shop_id: id }, { headers: getAuthHeaders() });
    await fetchShops();
    return result.data;
  };
  const changeConnection = async (action, id) => {
    const result = await axios.post(`${API}/customer/shops/${action}`, { shop_id: id }, { headers: getAuthHeaders() });
    await fetchShops();
    return result.data;
  };
  return <ShopContext.Provider value={{ currentShop, currentShopId, currentShopName: currentShop?.name || 'Select Shop',
    connectedShops, availableShops, mode, hasConnections: connectedShops.length > 0,
    loading: Boolean(user && token && !ready && !error), error, switchShop,
    connectToShop: id => changeConnection('connect', id), disconnectFromShop: id => changeConnection('disconnect', id), refreshShops: fetchShops }}>
    {children}
  </ShopContext.Provider>;
};
export default ShopContext;