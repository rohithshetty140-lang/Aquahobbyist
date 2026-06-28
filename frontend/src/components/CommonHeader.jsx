import { useNavigate } from 'react-router-dom';
import { useAuth, ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import RoleSwitcher from '@/components/RoleSwitcher';
import NotificationBell from '@/components/NotificationBell';
import { 
  Droplets,
  LogOut,
  Settings,
  User,
  ArrowLeft,
  Home
} from 'lucide-react';
import { motion } from 'framer-motion';

const CommonHeader = ({ title, subtitle, showBack = false, variant = 'light' }) => {
  const { user, logout, activeRole, isAdmin, isSuperAdmin } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleSettings = () => {
    navigate('/admin/settings');
  };

  const handleProfile = () => {
    navigate('/profile');
  };

  const handleHome = () => {
    // Navigate to role-appropriate home
    if (activeRole === ROLE_CUSTOMER) {
      navigate('/');
    } else if (activeRole === ROLE_EMPLOYEE) {
      navigate('/staff');
    } else if (activeRole === ROLE_SUPER_ADMIN) {
      navigate('/super-admin');
    } else if (activeRole === ROLE_SHOP_ADMIN) {
      navigate('/shop');
    } else {
      navigate('/');
    }
  };

  const isDark = variant === 'dark';
  const bgClass = isDark 
    ? 'bg-slate-900/90 border-white/10' 
    : 'bg-white/90 border-slate-100';
  const textClass = isDark ? 'text-white' : 'text-slate-900';
  const subtextClass = isDark ? 'text-white/60' : 'text-slate-500';
  const iconBtnClass = isDark 
    ? 'text-white/70 hover:text-white hover:bg-white/10' 
    : 'text-slate-600 hover:text-sky-600';

  return (
    <motion.header
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      className={`sticky top-0 ${bgClass} backdrop-blur-lg border-b z-50`}
    >
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
        {/* Left Section */}
        <div className="flex items-center gap-3">
          {showBack ? (
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate(-1)}
              className={iconBtnClass}
              data-testid="header-back-btn"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
          ) : (
            <Button
              variant="ghost"
              size="icon"
              onClick={handleHome}
              className={iconBtnClass}
              data-testid="header-home-btn"
            >
              <Home className="w-5 h-5" />
            </Button>
          )}
          
          <div className={`w-9 h-9 ${isDark ? 'bg-purple-600' : 'bg-sky-600'} rounded-xl flex items-center justify-center shadow-lg`}>
            <Droplets className="w-4 h-4 text-white" />
          </div>
          
          <div>
            <h1 className={`font-heading text-lg font-bold ${textClass}`}>{title || 'Aquaworld'}</h1>
            {subtitle && <p className={`text-xs ${subtextClass}`}>{subtitle}</p>}
          </div>
        </div>

        {/* Right Section */}
        <div className="flex items-center gap-1">
          {/* Role Switcher */}
          <RoleSwitcher variant={variant} />
          
          {/* Notification Bell */}
          <NotificationBell variant={variant} />
          
          {/* Profile */}
          <Button
            variant="ghost"
            size="icon"
            onClick={handleProfile}
            className={iconBtnClass}
            data-testid="header-profile-btn"
          >
            <User className="w-5 h-5" />
          </Button>
          
          {/* Settings - Show for admins */}
          {isAdmin() && (
            <Button
              variant="ghost"
              size="icon"
              onClick={handleSettings}
              className={iconBtnClass}
              data-testid="header-settings-btn"
            >
              <Settings className="w-5 h-5" />
            </Button>
          )}
          
          {/* Logout */}
          <Button
            variant="ghost"
            size="icon"
            onClick={handleLogout}
            className={`${iconBtnClass} hover:text-red-500`}
            data-testid="header-logout-btn"
          >
            <LogOut className="w-5 h-5" />
          </Button>
        </div>
      </div>
    </motion.header>
  );
};

export default CommonHeader;
