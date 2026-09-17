import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import BottomNav from '@/components/customer/BottomNav';
import AIAssistantPill from '@/components/customer/AIAssistantPill';
import ShopGalleryCarousel from '@/components/customer/ShopGalleryCarousel';
import MyActivities from '@/components/customer/MyActivities';
import RecentOrders from '@/components/customer/RecentOrders';
import ConnectWithShop from '@/components/customer/ConnectWithShop';
import NotificationBell from '@/components/NotificationBell';
import RoleSwitcher from '@/components/RoleSwitcher';
import ShopSelector from '@/components/customer/ShopSelector';
import { PendingInvitations } from '@/components/staff/PendingInvitations';
import { Droplets, Settings, LogOut, MapPin } from 'lucide-react';
import { motion } from 'framer-motion';

const CustomerHome = () => {
  const { user, isAdmin, logout } = useAuth();
  const { currentShop, loading: shopLoading } = useShop();
  const navigate = useNavigate();

  // Use current shop from context (multi-shop support)
  const shopName = currentShop?.name || 'Aquaworld Nature Gallery';
  const shopLocation = currentShop?.city || currentShop?.address || '';

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] pb-24 relative max-w-md mx-auto">
      {/* Header */}
      <motion.header
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="sticky top-0 z-50 bg-[#F8FAFC]/95 backdrop-blur-xl border-b border-slate-100"
      >
        <div className="px-4 py-3 flex items-center justify-between">
          {/* Logo & Shop Selector */}
          <div className="flex items-center gap-2.5">
            <div className="w-10 h-10 bg-slate-900 rounded-xl flex items-center justify-center">
              <Droplets className="w-5 h-5 text-white" />
            </div>
            <div>
              <ShopSelector variant="compact" showLabel={false} />
              {shopLocation && (
                <div className="flex items-center gap-1 text-[11px] text-slate-400 mt-0.5">
                  <MapPin className="w-3 h-3" />
                  {shopLocation}
                </div>
              )}
            </div>
          </div>
          
          {/* Right Actions */}
          <div className="flex items-center">
            <RoleSwitcher />
            <NotificationBell />
            {isAdmin() && (
              <button
                onClick={() => navigate('/admin/settings')}
                data-testid="header-admin-settings"
                className="w-9 h-9 flex items-center justify-center text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition-colors"
              >
                <Settings className="w-[18px] h-[18px]" />
              </button>
            )}
            <button
              onClick={handleLogout}
              data-testid="header-logout"
              className="w-9 h-9 flex items-center justify-center text-slate-400 hover:text-red-500 rounded-lg hover:bg-red-50 transition-colors"
            >
              <LogOut className="w-[18px] h-[18px]" />
            </button>
          </div>
        </div>
      </motion.header>

      {/* Welcome Message */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="px-6 pt-5 pb-1"
      >
        <p className="text-[11px] tracking-widest uppercase font-semibold text-slate-400">Welcome back</p>
        <h2 className="text-xl font-bold text-slate-800 mt-0.5">
          {user?.name?.split(' ')[0] || 'there'} 👋
        </h2>
      </motion.div>

      {/* Shop Gallery Carousel */}
      <div className="px-5 pt-4"><PendingInvitations /></div>
      {!currentShop && !shopLoading ? (
        <ShopSelector variant="prompt" />
      ) : (
        <>
          <ShopGalleryCarousel />
          <MyActivities />
          <RecentOrders />
          <ConnectWithShop />
          <AIAssistantPill />
        </>
      )}

      {/* Bottom Navigation */}
      <BottomNav />
    </div>
  );
};

export default CustomerHome;
