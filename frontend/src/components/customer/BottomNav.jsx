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
      className="fixed bottom-0 left-0 right-0 z-[100000] backdrop-blur-2xl bg-white/70 border-t border-white/40 shadow-[0_-8px_30px_rgba(0,0,0,0.04)] pb-safe isolate"
      data-testid="bottom-navigation"
    >
      <div className="max-w-md mx-auto pt-2 pb-2 px-6 flex justify-between items-center">
        {tabs.map((tab) => {
          const active = isActive(tab.path);
          return (
            <motion.button
              key={tab.id}
              onClick={() => navigate(tab.path)}
              whileTap={{ scale: 0.9 }}
              data-testid={`nav-${tab.id}-button`}
              className={`flex flex-col items-center gap-1 py-2 px-4 rounded-2xl transition-all duration-300 ${
                active 
                  ? 'bg-slate-900 text-white' 
                  : 'text-slate-400 hover:text-slate-600'
              }`}
            >
              <tab.icon 
                className="w-5 h-5" 
                strokeWidth={active ? 2.5 : 1.5} 
              />
              <span className={`text-[10px] font-semibold tracking-wide ${active ? 'text-white' : ''}`}>
                {tab.label}
              </span>
            </motion.button>
          );
        })}
      </div>
    </nav>
  );
};

export default BottomNav;
