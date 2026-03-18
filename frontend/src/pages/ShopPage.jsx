import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  ShoppingBag,
  Image,
  MessageSquare
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ShopPage = () => {
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [socialLinks, setSocialLinks] = useState({});

  useEffect(() => {
    fetchProducts();
    fetchSocialLinks();
  }, []);

  const fetchProducts = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
      
      // Extract unique categories
      const cats = ['All', ...new Set(response.data.map(p => p.category))];
      setCategories(cats);
    } catch (error) {
      console.error('Error fetching products:', error);
    }
    setIsLoading(false);
  };

  const fetchSocialLinks = async () => {
    try {
      const response = await axios.get(`${API}/settings/social`);
      setSocialLinks(response.data);
    } catch (error) {
      console.error('Error fetching social links:', error);
    }
  };

  const filteredProducts = selectedCategory === 'All' 
    ? products 
    : products.filter(p => p.category === selectedCategory);

  const handleBuyNow = (product) => {
    // Open WhatsApp with product inquiry
    if (socialLinks.whatsapp_number) {
      const message = encodeURIComponent(`Hi! I'm interested in buying:\n\n*${product.name}*\nPrice: ₹${product.price}\n\nPlease let me know the availability.`);
      window.open(`https://wa.me/${socialLinks.whatsapp_number}?text=${message}`, '_blank');
    } else if (socialLinks.whatsapp_link) {
      window.open(socialLinks.whatsapp_link, '_blank');
    } else {
      toast.info('Contact info not available. Please try again later.');
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => navigate('/')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-3 flex-1">
            <div className="w-10 h-10 bg-emerald-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-600/30">
              <ShoppingBag className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-xl font-bold text-slate-900">Shop</h1>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        {/* Categories */}
        {categories.length > 1 && (
          <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
            {categories.map((cat) => (
              <button
                key={cat}
                data-testid={`category-${cat.toLowerCase()}-btn`}
                onClick={() => setSelectedCategory(cat)}
                className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-all ${
                  selectedCategory === cat
                    ? 'bg-emerald-600 text-white'
                    : 'bg-white text-slate-600 border border-slate-200 hover:border-slate-300'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        )}

        {filteredProducts.length === 0 ? (
          <div className="text-center py-16">
            <ShoppingBag className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <h2 className="text-xl font-medium text-slate-600 mb-2">No products available</h2>
            <p className="text-slate-500">Check back later for new arrivals!</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {filteredProducts.map((product, index) => (
              <motion.div
                key={product.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className="bg-white rounded-xl overflow-hidden border border-slate-200 hover:shadow-lg transition-shadow"
              >
                {/* Product Image */}
                <div className="aspect-square bg-slate-100 flex items-center justify-center overflow-hidden">
                  {product.image_url ? (
                    <img 
                      src={product.image_url} 
                      alt={product.name}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <Image className="w-12 h-12 text-slate-300" />
                  )}
                </div>
                
                {/* Product Info */}
                <div className="p-4">
                  <h3 className="font-medium text-slate-900 line-clamp-1">{product.name}</h3>
                  <p className="text-sm text-slate-500 line-clamp-2 h-10 mt-1">{product.description}</p>
                  
                  <div className="flex items-center justify-between mt-3">
                    <p className="font-bold text-emerald-600 text-lg">₹{product.price}</p>
                    {product.stock > 0 ? (
                      <span className="text-xs text-emerald-600">In Stock</span>
                    ) : (
                      <span className="text-xs text-red-500">Out of Stock</span>
                    )}
                  </div>
                  
                  <Button
                    data-testid={`buy-${product.id}-btn`}
                    onClick={() => handleBuyNow(product)}
                    disabled={product.stock === 0}
                    className="w-full mt-3 bg-emerald-600 hover:bg-emerald-700 rounded-lg"
                    size="sm"
                  >
                    <MessageSquare className="w-4 h-4 mr-2" /> Buy via WhatsApp
                  </Button>
                </div>
              </motion.div>
            ))}
          </div>
        )}

        {/* Info Note */}
        <div className="mt-8 p-4 bg-sky-50 rounded-xl border border-sky-100">
          <p className="text-sm text-sky-700 text-center">
            💬 All purchases are made via WhatsApp. Click "Buy" to send a message directly to us!
          </p>
        </div>
      </div>
    </div>
  );
};

export default ShopPage;
