import { useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useShop } from '@/context/ShopContext';
export const useAppBack = () => {
  const navigate = useNavigate(); const { pathname } = useLocation(); const { mode } = useShop();
  return useCallback(() => {
    if (Number(window.history.state?.idx) > 0) { navigate(-1); return; }
    const home = mode === 'owner' ? '/shop' : mode === 'staff' ? '/staff' : mode === 'platform' ? '/super-admin' : '/customer';
    if (pathname !== home) navigate(home, { replace: true });
  }, [navigate, pathname, mode]);
};