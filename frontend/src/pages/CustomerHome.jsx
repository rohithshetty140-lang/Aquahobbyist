import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import BottomNav from '@/components/customer/BottomNav';
import AIAssistantPill from '@/components/customer/AIAssistantPill';
import ShopGalleryCarousel from '@/components/customer/ShopGalleryCarousel';
import MyActivities from '@/components/customer/MyActivities';
import RecentOrders from '@/components/customer/RecentOrders';
import ConnectWithShop from '@/components/customer/ConnectWithShop';
import NotificationBell from '@/components/NotificationBell';
import RoleSwitcher from '@/components/RoleSwitcher';
import { Droplets, Settings, MapPin } from 'lucide-react';
import { motion } from 'framer-motion';

const CustomerHome = () => {
  const { user, isAdmin } = useAuth();
  const navigate = useNavigate();

  // Shop info (future: will be fetched from user's associated shop)
  const shopInfo = {
    id: 'AQ001',
    name: 'Aquaworld Nature Gallery',
    location: 'Hiranandani, Thane'
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] pb-28 relative max-w-md mx-auto">
      {/* Header */}
      <motion.header
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="sticky top-0 z-50 bg-[#F8FAFC]/90 backdrop-blur-xl border-b border-slate-100/50"
      >
        <div className="px-6 py-4 flex items-center justify-between">
          {/* Logo & Shop Info */}
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 bg-slate-900 rounded-2xl flex items-center justify-center shadow-lg">
              <Droplets className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900 tracking-tight">{shopInfo.name}</h1>
              <div className="flex items-center gap-1 text-xs text-slate-400">
                <MapPin className="w-3 h-3" />
                {shopInfo.location}
              </div>
            </div>
          </div>
          
          {/* Right Actions */}
          <div className="flex items-center gap-1">
            <RoleSwitcher />
            <NotificationBell />
            {isAdmin() && (
              <button
                onClick={() => navigate('/admin/settings')}
                data-testid="header-admin-settings"
                className="w-10 h-10 flex items-center justify-center text-slate-400 hover:text-slate-600 rounded-xl hover:bg-slate-100 transition-colors"
              >
                <Settings className="w-5 h-5" />
              </button>
            )}
          </div>
        </div>
      </motion.header>

      {/* Welcome Message */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="px-6 pt-6 pb-2"
      >
        <p className="text-xs tracking-[0.15em] uppercase font-bold text-slate-400">Welcome back</p>
        <h2 className="text-2xl tracking-tight font-bold text-slate-800 mt-1">
          {user?.name?.split(' ')[0] || 'there'} 👋
        </h2>
      </motion.div>

      {/* Shop Gallery Carousel */}
      <ShopGalleryCarousel />

      {/* My Activities */}
      <MyActivities />

      {/* Recent Orders */}
      <RecentOrders />

      {/* Connect With Your Shop */}
      <ConnectWithShop />

      {/* AI Assistant Section */}
      <AIAssistantPill />

      {/* Footer */}
      <motion.footer
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.5 }}
        className="px-6 py-8 text-center"
      >
        <p className="text-[10px] text-slate-400 tracking-wide">
          {shopInfo.name} • {shopInfo.location}
        </p>
        <p className="text-[10px] text-slate-300 mt-1">Shop ID: {shopInfo.id}</p>
      </motion.footer>

      {/* Bottom Navigation */}
      <BottomNav />
    </div>
  );
};

export default CustomerHome;
