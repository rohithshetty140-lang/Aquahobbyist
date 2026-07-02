import { useNavigate, useLocation } from 'react-router-dom';
import { Home, ShoppingBag, Wrench, User } from 'lucide-react';
import { motion } from 'framer-motion';

const BottomNav = () => {
  const navigate = useNavigate();
  const location = useLocation();
  
  const tabs = [
    { id: 'home', label: 'Home', icon: Home, path: '/customer' },
    { id: 'shop', label: 'Shop', icon: ShoppingBag, path: '/store' },
    { id: 'book', label: 'Book', icon: Wrench, path: '/book' },
    { id: 'profile', label: 'Profile', icon: User, path: '/profile' },
  ];
  
  const isActive = (path) => {
    if (path === '/customer') return location.pathname === '/customer' || location.pathname === '/';
    return location.pathname.startsWith(path);
  };

  return (
    <nav 
      className="fixed bottom-0 left-0 right-0 z-[100000] bg-white border-t border-slate-100 shadow-[0_-2px_10px_rgba(0,0,0,0.03)]"
      style={{ paddingBottom: 'env(safe-area-inset-bottom, 4px)' }}
      data-testid="bottom-navigation"
    >
      <div className="max-w-md mx-auto px-2 py-1.5">
        <div className="flex justify-around items-center">
          {tabs.map((tab) => {
            const active = isActive(tab.path);
            return (
              <motion.button
                key={tab.id}
                onClick={() => navigate(tab.path)}
                whileTap={{ scale: 0.92 }}
                data-testid={`nav-${tab.id}-button`}
                className={`flex flex-col items-center justify-center py-1.5 px-4 rounded-lg transition-colors min-w-[64px] ${
                  active 
                    ? 'text-slate-900' 
                    : 'text-slate-400'
                }`}
              >
                <tab.icon 
                  className={`w-5 h-5 mb-0.5 ${active ? 'stroke-[2.5]' : 'stroke-[1.5]'}`}
                />
                <span className={`text-[10px] font-medium ${active ? 'font-semibold' : ''}`}>
                  {tab.label}
                </span>
                {active && (
                  <motion.div 
                    layoutId="activeTab"
                    className="absolute -bottom-0.5 w-8 h-0.5 bg-slate-900 rounded-full"
                  />
                )}
              </motion.button>
            );
          })}
        </div>
      </div>
    </nav>
  );
};

export default BottomNav;
