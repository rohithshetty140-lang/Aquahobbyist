import { useState, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import { MessageCircle, Instagram, Phone, ExternalLink } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ConnectWithShop = () => {
  const { getAuthHeaders } = useAuth();
  const [socialLinks, setSocialLinks] = useState({
    whatsapp_number: '',
    whatsapp_link: '',
    instagram_link: '',
    whatsapp_active: false,
    instagram_active: false
  });
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchSocialLinks();
  }, []);

  const fetchSocialLinks = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/settings/social`);
      setSocialLinks(response.data || {});
    } catch (error) {
      console.error('Error fetching social links:', error);
    }
    setIsLoading(false);
  };

  const handleWhatsApp = () => {
    if (socialLinks.whatsapp_link) {
      window.open(socialLinks.whatsapp_link, '_blank');
    } else if (socialLinks.whatsapp_number) {
      window.open(`https://wa.me/${socialLinks.whatsapp_number}`, '_blank');
    }
  };

  const handleInstagram = () => {
    if (socialLinks.instagram_link) {
      window.open(socialLinks.instagram_link, '_blank');
    }
  };

  // Don't show section if no links are configured
  const hasAnyLink = socialLinks.whatsapp_active || socialLinks.instagram_active;

  if (isLoading) {
    return (
      <section className="px-6 py-6">
        <div className="animate-pulse h-24 bg-slate-100 rounded-3xl"></div>
      </section>
    );
  }

  if (!hasAnyLink) {
    return null;
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4 }}
      className="px-6 py-6"
      data-testid="connect-with-shop-section"
    >
      {/* Section Header */}
      <div className="flex items-center gap-2 mb-4">
        <Phone className="w-4 h-4 text-slate-400" />
        <h2 className="text-sm font-bold text-slate-500 tracking-wide uppercase">Connect With Your Shop</h2>
      </div>

      {/* Social Links */}
      <div className="flex gap-3">
        {/* WhatsApp */}
        {socialLinks.whatsapp_active && (
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={handleWhatsApp}
            data-testid="shop-whatsapp-button"
            className="flex-1 bg-emerald-50 hover:bg-emerald-100 border border-emerald-100 rounded-2xl p-4 flex items-center gap-3 transition-all group"
          >
            <div className="w-12 h-12 bg-emerald-500 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-500/30 group-hover:scale-105 transition-transform">
              <MessageCircle className="w-6 h-6 text-white" />
            </div>
            <div className="text-left flex-1">
              <p className="font-semibold text-emerald-800">WhatsApp</p>
              <p className="text-xs text-emerald-600">Chat with us</p>
            </div>
            <ExternalLink className="w-4 h-4 text-emerald-400" />
          </motion.button>
        )}

        {/* Instagram */}
        {socialLinks.instagram_active && (
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={handleInstagram}
            data-testid="shop-instagram-button"
            className="flex-1 bg-purple-50 hover:bg-purple-100 border border-purple-100 rounded-2xl p-4 flex items-center gap-3 transition-all group"
          >
            <div className="w-12 h-12 bg-gradient-to-br from-purple-500 via-pink-500 to-orange-400 rounded-xl flex items-center justify-center shadow-lg shadow-purple-500/30 group-hover:scale-105 transition-transform">
              <Instagram className="w-6 h-6 text-white" />
            </div>
            <div className="text-left flex-1">
              <p className="font-semibold text-purple-800">Instagram</p>
              <p className="text-xs text-purple-600">Follow us</p>
            </div>
            <ExternalLink className="w-4 h-4 text-purple-400" />
          </motion.button>
        )}
      </div>
    </motion.section>
  );
};

export default ConnectWithShop;
