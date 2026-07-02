import { useState, useEffect } from 'react';
import { MessageCircle, Instagram, Phone } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ConnectWithShop = () => {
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

  const hasAnyLink = socialLinks.whatsapp_active || socialLinks.instagram_active;

  if (isLoading) {
    return (
      <section className="px-6 py-4">
        <div className="animate-pulse h-12 bg-slate-100 rounded-xl"></div>
      </section>
    );
  }

  if (!hasAnyLink) {
    return null;
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="px-6 py-4"
      data-testid="connect-with-shop-section"
    >
      {/* Section Header */}
      <div className="flex items-center gap-1.5 mb-3">
        <Phone className="w-3.5 h-3.5 text-slate-400" />
        <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">Connect</span>
      </div>

      {/* Compact Social Links - Single Row */}
      <div className="flex gap-2">
        {socialLinks.whatsapp_active && (
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={handleWhatsApp}
            data-testid="shop-whatsapp-button"
            className="flex-1 bg-emerald-50 hover:bg-emerald-100 border border-emerald-100 rounded-xl py-3 px-4 flex items-center justify-center gap-2 transition-colors"
          >
            <MessageCircle className="w-5 h-5 text-emerald-600" />
            <span className="font-semibold text-sm text-emerald-700">WhatsApp</span>
          </motion.button>
        )}

        {socialLinks.instagram_active && (
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={handleInstagram}
            data-testid="shop-instagram-button"
            className="flex-1 bg-purple-50 hover:bg-purple-100 border border-purple-100 rounded-xl py-3 px-4 flex items-center justify-center gap-2 transition-colors"
          >
            <Instagram className="w-5 h-5 text-purple-600" />
            <span className="font-semibold text-sm text-purple-700">Instagram</span>
          </motion.button>
        )}
      </div>
    </motion.section>
  );
};

export default ConnectWithShop;
