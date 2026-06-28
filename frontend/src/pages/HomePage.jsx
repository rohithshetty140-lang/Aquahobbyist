import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import RoleSwitcher from '@/components/RoleSwitcher';
import NotificationBell from '@/components/NotificationBell';
import { 
  Droplets, 
  Calendar, 
  MessageCircle, 
  MapPin, 
  LogOut,
  Settings,
  ChevronRight,
  MessageSquare,
  Instagram,
  ShoppingBag,
  Camera,
  User
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const HomePage = () => {
  const { user, logout, isAdmin, dashboards } = useAuth();
  const navigate = useNavigate();
  const [socialLinks, setSocialLinks] = useState({
    whatsapp_active: false,
    instagram_active: false,
    whatsapp_link: null,
    instagram_link: null
  });

  useEffect(() => {
    fetchSocialLinks();
  }, []);

  const fetchSocialLinks = async () => {
    try {
      const response = await axios.get(`${API}/settings/social`);
      setSocialLinks(response.data);
    } catch (error) {
      console.error('Error fetching social links:', error);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleWhatsApp = () => {
    if (socialLinks.whatsapp_active && socialLinks.whatsapp_link) {
      window.open(socialLinks.whatsapp_link, '_blank');
    } else if (socialLinks.whatsapp_active && socialLinks.whatsapp_number) {
      window.open(`https://wa.me/${socialLinks.whatsapp_number}`, '_blank');
    }
  };

  const handleInstagram = () => {
    if (socialLinks.instagram_active && socialLinks.instagram_link) {
      window.open(socialLinks.instagram_link, '_blank');
    }
  };

  const menuItems = [
    {
      id: 'book',
      title: 'Book Service',
      description: 'Schedule aquarium setup or maintenance',
      icon: Calendar,
      color: 'bg-sky-600',
      shadowColor: 'shadow-sky-600/30',
      path: '/book',
      featured: true
    },
    {
      id: 'shop',
      title: 'Shop',
      description: 'Browse aquarium products',
      icon: ShoppingBag,
      color: 'bg-purple-600',
      shadowColor: 'shadow-purple-600/30',
      path: '/shop',
      featured: false
    },
    {
      id: 'ai',
      title: 'Ask AI',
      description: 'Get fish care guidance',
      icon: MessageCircle,
      color: 'bg-emerald-600',
      shadowColor: 'shadow-emerald-600/30',
      path: '/ask-ai',
      featured: false
    },
    {
      id: 'address',
      title: 'Set Address for Service',
      description: user?.address_line1 ? 'Update your service location' : 'Add your service location',
      icon: MapPin,
      color: 'bg-amber-500',
      shadowColor: 'shadow-amber-500/30',
      path: '/address',
      featured: false
    },
    {
      id: 'photos',
      title: 'Photos',
      description: 'View our setup & maintenance gallery',
      icon: Camera,
      color: 'bg-rose-500',
      shadowColor: 'shadow-rose-500/30',
      path: '/gallery',
      featured: false
    }
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Decorative blobs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-sky-100 rounded-full blur-3xl opacity-60" />
        <div className="absolute bottom-0 -left-40 w-96 h-96 bg-blue-100 rounded-full blur-3xl opacity-40" />
      </div>

      <div className="relative z-10 p-6 max-w-lg mx-auto">
        {/* Header */}
        <motion.header
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="flex items-center justify-between mb-8"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-sky-600 rounded-xl flex items-center justify-center shadow-lg shadow-sky-600/30">
              <Droplets className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-heading text-lg font-bold text-slate-900">Aquaworld Nature Gallery</h1>
              <p className="text-xs text-slate-500">Thane</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {/* Role Switcher - shows for users with multiple roles */}
            <RoleSwitcher />
            {/* Notification Bell */}
            <NotificationBell />
            {/* Profile */}
            <Button
              variant="ghost"
              size="icon"
              data-testid="profile-btn"
              onClick={() => navigate('/profile')}
              className="text-slate-600 hover:text-sky-600"
            >
              <User className="w-5 h-5" />
            </Button>
            {isAdmin() && (
              <Button
                variant="ghost"
                size="icon"
                data-testid="admin-btn"
                onClick={() => navigate('/admin')}
                className="text-slate-600 hover:text-sky-600"
              >
                <Settings className="w-5 h-5" />
              </Button>
            )}
            <Button
              variant="ghost"
              size="icon"
              data-testid="logout-btn"
              onClick={handleLogout}
              className="text-slate-600 hover:text-red-500"
            >
              <LogOut className="w-5 h-5" />
            </Button>
          </div>
        </motion.header>

        {/* Welcome Message */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.1 }}
          className="mb-8"
        >
          <h2 className="font-heading text-2xl font-bold text-slate-900">
            Hello, {user?.name?.split(' ')[0]} 👋
          </h2>
          <p className="text-slate-500 mt-1">How can we help you today?</p>
        </motion.div>

        {/* Menu Grid */}
        <div className="space-y-4">
          {menuItems.map((item, index) => (
            <motion.div
              key={item.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: 0.2 + index * 0.1 }}
            >
              <button
                data-testid={`menu-${item.id}-btn`}
                onClick={() => navigate(item.path)}
                className={`w-full text-left bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-6 shadow-sm hover:shadow-md hover:scale-[1.02] active:scale-[0.98] transition-all duration-300 ${
                  item.featured ? 'ring-2 ring-sky-200' : ''
                }`}
              >
                <div className="flex items-center gap-4">
                  <div className={`w-12 h-12 ${item.color} rounded-xl flex items-center justify-center shadow-lg ${item.shadowColor}`}>
                    <item.icon className="w-6 h-6 text-white" />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-heading font-semibold text-slate-900">{item.title}</h3>
                    <p className="text-sm text-slate-500">{item.description}</p>
                  </div>
                  <ChevronRight className="w-5 h-5 text-slate-400" />
                </div>
              </button>
            </motion.div>
          ))}
        </div>

        {/* Social Connect Buttons */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.6 }}
          className="mt-6"
        >
          <p className="text-sm text-slate-500 mb-3 text-center">Connect with us</p>
          <div className="flex gap-3 justify-center">
            {/* WhatsApp Button */}
            <button
              data-testid="whatsapp-btn"
              onClick={handleWhatsApp}
              disabled={!socialLinks.whatsapp_active}
              className={`flex items-center gap-2 px-4 py-3 rounded-xl border transition-all ${
                socialLinks.whatsapp_active 
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-700 hover:bg-emerald-100 cursor-pointer' 
                  : 'bg-slate-50 border-slate-200 text-slate-400 cursor-not-allowed'
              }`}
            >
              <MessageSquare className="w-5 h-5" />
              <span className="text-sm font-medium">
                {socialLinks.whatsapp_active ? 'WhatsApp' : 'WhatsApp (Coming Soon)'}
              </span>
            </button>

            {/* Instagram Button */}
            <button
              data-testid="instagram-btn"
              onClick={handleInstagram}
              disabled={!socialLinks.instagram_active}
              className={`flex items-center gap-2 px-4 py-3 rounded-xl border transition-all ${
                socialLinks.instagram_active 
                  ? 'bg-purple-50 border-purple-200 text-purple-700 hover:bg-purple-100 cursor-pointer' 
                  : 'bg-slate-50 border-slate-200 text-slate-400 cursor-not-allowed'
              }`}
            >
              <Instagram className="w-5 h-5" />
              <span className="text-sm font-medium">
                {socialLinks.instagram_active ? 'Instagram' : 'Instagram (Coming Soon)'}
              </span>
            </button>
          </div>
        </motion.div>

        {/* Footer */}
        <motion.footer
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.4, delay: 0.7 }}
          className="mt-12 text-center"
        >
          <p className="text-xs text-slate-400">
            Aquaworld Nature Gallery • Professional Aquarium Service — Hiranandani, Thane
          </p>
        </motion.footer>
      </div>
    </div>
  );
};

export default HomePage;
