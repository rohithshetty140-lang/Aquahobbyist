import { useNavigate, useLocation } from 'react-router-dom';
import { Home, Wrench, Package, User } from 'lucide-react';
import { motion } from 'framer-motion';

const BottomNav = () => {
  const navigate = useNavigate();
  const location = useLocation();
  
  const tabs = [
    { id: 'home', label: 'Home', icon: Home, path: '/customer' },
    { id: 'book', label: 'Book', icon: Wrench, path: '/book' },
    { id: 'orders', label: 'Orders', icon: Package, path: '/orders' },
    { id: 'profile', label: 'Profile', icon: User, path: '/profile' },
  ];
  
  const isActive = (path) => {
    if (path === '/customer') return location.pathname === '/customer' || location.pathname === '/';
    return location.pathname.startsWith(path);
  };

  return (
    <nav 
      className="fixed bottom-0 left-0 right-0 z-[100000] bg-white/95 backdrop-blur-xl border-t border-slate-100 shadow-[0_-4px_20px_rgba(0,0,0,0.05)]"
      style={{ paddingBottom: 'env(safe-area-inset-bottom, 8px)' }}
      data-testid="bottom-navigation"
    >
      <div className="max-w-md mx-auto px-4 sm:px-6 py-2">
        <div className="flex justify-around items-center">
          {tabs.map((tab) => {
            const active = isActive(tab.path);
            return (
              <motion.button
                key={tab.id}
                onClick={() => navigate(tab.path)}
                whileTap={{ scale: 0.9 }}
                data-testid={`nav-${tab.id}-button`}
                className={`flex flex-col items-center gap-0.5 py-2 px-3 sm:px-5 rounded-xl transition-all duration-200 min-w-[60px] ${
                  active 
                    ? 'bg-slate-900 text-white shadow-lg shadow-slate-900/20' 
                    : 'text-slate-400 hover:text-slate-600 hover:bg-slate-50'
                }`}
              >
                <tab.icon 
                  className={`w-5 h-5 ${active ? 'stroke-[2.5]' : 'stroke-[1.5]'}`}
                />
                <span className={`text-[10px] font-semibold tracking-wide ${active ? 'text-white' : ''}`}>
                  {tab.label}
                </span>
              </motion.button>
            );
          })}
        </div>
      </div>
    </nav>
  );
};

export default BottomNav;
