import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  ShoppingBag,
  ShoppingCart,
  Plus,
  Minus,
  Trash2,
  Check,
  X,
  Package,
  CreditCard,
  Search,
  Clock,
  ChevronRight,
  Star,
  Fish,
  Droplets,
  Leaf,
  Lightbulb,
  Sparkles,
  Pill
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import BottomNav from '@/components/customer/BottomNav';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Category icons mapping
const categoryIcons = {
  'Fish Food': Fish,
  'Water Care': Droplets,
  'Filters': Package,
  'Air Pumps': Sparkles,
  'Lights': Lightbulb,
  'Plants': Leaf,
  'Decorations': Sparkles,
  'Medicines': Pill,
  'General': Package,
  'Dry': Package,
  'Food': Fish,
};

// Lazy loaded image component
const LazyImage = ({ src, alt, className }) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  
  const imgSrc = src?.startsWith('/api') 
    ? `${process.env.REACT_APP_BACKEND_URL}${src}` 
    : src;

  return (
    <div className={`relative ${className}`}>
      {!loaded && !error && (
        <Skeleton className="absolute inset-0" />
      )}
      {!error ? (
        <img
          src={imgSrc}
          alt={alt}
          loading="lazy"
          onLoad={() => setLoaded(true)}
          onError={() => setError(true)}
          className={`w-full h-full object-cover transition-opacity duration-300 ${loaded ? 'opacity-100' : 'opacity-0'}`}
        />
      ) : (
        <div className="w-full h-full bg-slate-100 flex items-center justify-center">
          <Package className="w-8 h-8 text-slate-300" />
        </div>
      )}
    </div>
  );
};

const readCart = (key) => {
  try { return JSON.parse(localStorage.getItem(key)) || {}; } catch (e) { return {}; }
};

const newCheckoutKey = () => (window.crypto?.randomUUID ? window.crypto.randomUUID() : `ck${Date.now()}${Math.random().toString(36).slice(2, 10)}`).replace(/[^a-zA-Z0-9_-]/g, '');

const loadRazorpayScript = () => new Promise((resolve, reject) => {
  if (window.Razorpay) return resolve();
  const script = document.createElement('script');
  script.src = 'https://checkout.razorpay.com/v1/checkout.js';
  script.onload = resolve;
  script.onerror = () => reject(new Error('Unable to load the payment gateway'));
  document.body.appendChild(script);
});

const ShopPage = () => {
  const navigate = useNavigate();
  const { getAuthHeaders, user } = useAuth();
  const { currentShopId } = useShop();
  const [isLoading, setIsLoading] = useState(true);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [minOrderValue, setMinOrderValue] = useState(0);
  const [upiSettings, setUpiSettings] = useState({});
  const [upiConfigured, setUpiConfigured] = useState(false);
  
  // Product detail
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailQuantity, setDetailQuantity] = useState(1);
  
  // Cart state (persisted per shop so navigation never empties the cart)
  const cartKey = `matsya:cart:${currentShopId || 'default'}`;
  const [cart, setCart] = useState(() => readCart(cartKey));
  const loadedKey = useRef(cartKey);
  useEffect(() => {
    if (loadedKey.current !== cartKey) {
      loadedKey.current = cartKey;
      setCart(readCart(cartKey));
      return;
    }
    try { localStorage.setItem(cartKey, JSON.stringify(cart)); } catch (e) { /* storage unavailable */ }
  }, [cart, cartKey]);
  const [cartOpen, setCartOpen] = useState(false);
  const [isOrdering, setIsOrdering] = useState(false);
  
  // Checkout
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [orderSuccess, setOrderSuccess] = useState(false);
  const [currentOrder, setCurrentOrder] = useState(null);
  const [paymentMethod, setPaymentMethod] = useState('cod');
  const [methods, setMethods] = useState({ cod: true, upi: false, razorpay: false });
  const [deliveryCharge, setDeliveryCharge] = useState(0);
  const [upiReference, setUpiReference] = useState('');

  useEffect(() => {
    fetchProducts();
    fetchConfig();
  }, [currentShopId]); // Re-fetch when shop changes

  const fetchProducts = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
      const cats = [...new Set(response.data.map(p => p.category).filter(Boolean))];
      setCategories(cats);
    } catch (error) {
      console.error('Error fetching products:', error);
    }
    setIsLoading(false);
  };

  const fetchConfig = async () => {
    try {
      // Include shop context for shop-specific config (including UPI)
      const headers = {};
      if (currentShopId) {
        headers['X-Shop-Id'] = currentShopId;
      }
      const response = await axios.get(`${API}/config/public`, { headers });
      // Use 0 as default if not set (no minimum order requirement)
      const minOrder = response.data.min_product_order_value ?? 0;
      setMinOrderValue(minOrder);
      setUpiSettings({
        enabled: response.data.upi_enabled,
        id: response.data.upi_id,
        number: response.data.upi_number,
        qrUrl: response.data.upi_qr_url
      });
      // Track if UPI is actually configured for this shop
      setUpiConfigured(response.data.upi_configured === true);
      setDeliveryCharge(response.data.delivery_charge ?? 0);
      const available = {
        cod: response.data.cod_enabled !== false,
        upi: response.data.upi_enabled === true,
        razorpay: response.data.online_enabled === true
      };
      setMethods(available);
      setPaymentMethod(available.cod ? 'cod' : available.razorpay ? 'razorpay' : 'upi');
    } catch (error) {
      console.error('Error fetching config:', error);
      setMinOrderValue(0); // Default to no minimum on error
      setUpiConfigured(false);
    }
  };

  const filteredProducts = products.filter(p => {
    const matchesCategory = !selectedCategory || p.category === selectedCategory;
    const matchesSearch = !searchQuery || 
      p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.category?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  // Show filtered products when searching, otherwise show top 6
  const displayProducts = searchQuery ? filteredProducts : products.slice(0, 6);
  const isSearching = searchQuery.length > 0;

  const openProductDetail = (product) => {
    setSelectedProduct(product);
    setDetailQuantity(cart[product.id]?.quantity || 1);
    setDetailOpen(true);
  };

  const addToCart = useCallback((product, quantity = 1) => {
    if (product.stock <= 0) {
      toast.error('Product out of stock');
      return;
    }
    setCart(prev => {
      const currentQty = prev[product.id]?.quantity || 0;
      const newQty = currentQty + quantity;
      if (newQty > product.stock) {
        toast.error('Maximum stock reached');
        return prev;
      }
      return {
        ...prev,
        [product.id]: { product, quantity: newQty }
      };
    });
    toast.success(`Added to cart!`, { duration: 1500 });
  }, []);

  const updateQuantity = (productId, delta) => {
    setCart(prev => {
      const item = prev[productId];
      if (!item) return prev;
      
      const newQty = item.quantity + delta;
      if (newQty <= 0) {
        const { [productId]: _, ...rest } = prev;
        return rest;
      }
      if (newQty > item.product.stock) {
        toast.error('Maximum stock reached');
        return prev;
      }
      return { ...prev, [productId]: { ...item, quantity: newQty } };
    });
  };

  const removeFromCart = (productId) => {
    setCart(prev => {
      const { [productId]: _, ...rest } = prev;
      return rest;
    });
  };

  const addFromDetail = () => {
    if (!selectedProduct) return;
    const currentInCart = cart[selectedProduct.id]?.quantity || 0;
    const toAdd = detailQuantity - currentInCart;
    if (toAdd > 0) {
      addToCart(selectedProduct, toAdd);
    } else if (toAdd < 0) {
      setCart(prev => ({
        ...prev,
        [selectedProduct.id]: { product: selectedProduct, quantity: detailQuantity }
      }));
    }
    setDetailOpen(false);
  };

  const cartItems = Object.values(cart);
  const cartTotal = cartItems.reduce((sum, item) => sum + (item.product.price * item.quantity), 0);
  const subtotalPaise = cartItems.reduce((sum, item) => sum + Math.round(item.product.price * 100) * item.quantity, 0);
  const payableTotal = cartTotal + deliveryCharge;
  const cartCount = cartItems.reduce((sum, item) => sum + item.quantity, 0);
  const canCheckout = minOrderValue === 0 || cartTotal >= minOrderValue;
  const amountNeeded = minOrderValue - cartTotal;

  const handleCheckout = () => {
    if (!canCheckout) {
      toast.error(`Minimum order: ₹${minOrderValue}. Add ₹${amountNeeded} more.`);
      return;
    }
    setCartOpen(false);
    setCheckoutOpen(true);
  };

  const handlePlaceOrder = async () => {
    // Final validation before placing order
    if (!canCheckout) {
      toast.error(`Minimum order: ₹${minOrderValue}. Add ₹${amountNeeded} more.`);
      return;
    }

    setIsOrdering(true);
    try {
      const response = await axios.post(`${API}/orders`, {
        items: cartItems.map(item => ({
          product_id: item.product.id,
          quantity: item.quantity
        })),
        payment_method: paymentMethod,
        checkout_key: newCheckoutKey(),
        expected_total_paise: subtotalPaise + Math.round(deliveryCharge * 100),
        notes: ''
      }, { headers: getAuthHeaders() });
      
      const order = response.data;
      setCurrentOrder(order);
      setCart({});
      setCheckoutOpen(false);
      setOrderSuccess(true);
      if (paymentMethod === 'razorpay') {
        await payOnline(order);
      }
    } catch (error) {
      console.error('Order error:', error);
      toast.error(error.response?.data?.detail || 'Order failed');
    }
    setIsOrdering(false);
  };

  const payOnline = async (order) => {
    try {
      const start = await axios.post(`${API}/orders/${order.id}/payment/start`, {}, { headers: getAuthHeaders() });
      if (start.data.already_verified) {
        setCurrentOrder(start.data.order);
        toast.success('Payment already confirmed');
        return;
      }
      await loadRazorpayScript();
      const checkoutWindow = new window.Razorpay({
        key: start.data.key_id,
        order_id: start.data.razorpay_order_id,
        amount: start.data.amount,
        currency: start.data.currency,
        name: 'Aquaworld Nature Gallery',
        description: `Order ${order.order_number || ''}`.trim(),
        handler: async (result) => {
          try {
            const verified = await axios.post(`${API}/orders/${order.id}/payment/verify`, {
              razorpay_order_id: result.razorpay_order_id,
              razorpay_payment_id: result.razorpay_payment_id,
              razorpay_signature: result.razorpay_signature
            }, { headers: getAuthHeaders() });
            setCurrentOrder(verified.data);
            toast.success(verified.data.payment_status === 'paid' ? 'Payment confirmed' : 'Payment is being confirmed');
          } catch (e) {
            toast.error(e.response?.data?.detail || 'Payment could not be verified');
          }
        },
        modal: { ondismiss: () => toast.info('Payment not completed. You can pay from My Orders.') }
      });
      checkoutWindow.open();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Unable to start online payment');
    }
  };

  const submitUpiReference = async () => {
    if (!currentOrder) return;
    if (!upiReference.trim()) {
      toast.error('Enter the UPI reference number');
      return;
    }
    try {
      const response = await axios.patch(`${API}/orders/${currentOrder.id}/mark-paid`, { reference: upiReference.trim() }, {
        headers: getAuthHeaders()
      });
      setCurrentOrder(response.data);
      setUpiReference('');
      toast.success('Reference submitted. The shop will verify your payment.');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit reference');
    }
  };

  const getCategoryIcon = (category) => {
    return categoryIcons[category] || Package;
  };

  // If a category is selected, show product list view
  if (selectedCategory) {
    return (
      <div className="min-h-screen bg-slate-50 pb-24">
        {/* Header */}
        <header className="sticky top-0 bg-white border-b border-slate-100 z-30">
          <div className="max-w-2xl mx-auto px-4 py-3 flex items-center gap-3">
            <button
              onClick={() => setSelectedCategory(null)}
              data-testid="back-to-categories"
              className="w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>
            <h1 className="flex-1 text-lg font-bold text-slate-900">{selectedCategory}</h1>
            <button
              onClick={() => setCartOpen(true)}
              data-testid="cart-btn-category"
              className="relative w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg"
            >
              <ShoppingCart className="w-5 h-5" />
              {cartCount > 0 && (
                <span className="absolute -top-1 -right-1 w-5 h-5 bg-purple-600 text-white text-xs font-bold rounded-full flex items-center justify-center">
                  {cartCount}
                </span>
              )}
            </button>
          </div>
        </header>

        {/* Products Grid */}
        <div className="max-w-2xl mx-auto p-4">
          {filteredProducts.length === 0 ? (
            <div className="text-center py-16">
              <Package className="w-16 h-16 mx-auto text-slate-300 mb-4" />
              <h2 className="text-lg font-medium text-slate-600">No products in this category</h2>
            </div>
          ) : (
            <div className="space-y-3">
              {filteredProducts.map((product, index) => (
                <motion.div
                  key={product.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.03 }}
                  data-testid={`product-card-${product.id}`}
                  className="bg-white rounded-xl p-3 border border-slate-100 shadow-sm flex gap-3"
                >
                  <div 
                    onClick={() => openProductDetail(product)}
                    className="w-20 h-20 rounded-lg overflow-hidden shrink-0 cursor-pointer"
                  >
                    <LazyImage src={product.image_url} alt={product.name} className="w-full h-full" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 
                      onClick={() => openProductDetail(product)}
                      className="font-semibold text-slate-900 text-sm cursor-pointer hover:text-purple-600"
                    >
                      {product.name}
                    </h3>
                    {product.description && (
                      <p className="text-xs text-slate-400 line-clamp-1">{product.description}</p>
                    )}
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-lg font-bold text-purple-600">₹{product.price}</span>
                      {product.stock > 0 ? (
                        <span className="text-xs text-emerald-600 font-medium">In Stock</span>
                      ) : (
                        <span className="text-xs text-red-500 font-medium">Out of Stock</span>
                      )}
                    </div>
                    <div className="mt-2">
                      {cart[product.id] ? (
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => updateQuantity(product.id, -1)}
                            className="w-7 h-7 rounded-lg bg-slate-100 flex items-center justify-center"
                          >
                            <Minus className="w-4 h-4" />
                          </button>
                          <span className="w-8 text-center font-semibold text-sm">{cart[product.id].quantity}</span>
                          <button
                            onClick={() => updateQuantity(product.id, 1)}
                            className="w-7 h-7 rounded-lg bg-slate-100 flex items-center justify-center"
                          >
                            <Plus className="w-4 h-4" />
                          </button>
                        </div>
                      ) : (
                        <Button
                          size="sm"
                          onClick={() => addToCart(product, 1)}
                          disabled={product.stock <= 0}
                          className="h-7 px-3 bg-purple-600 hover:bg-purple-700 text-xs rounded-lg"
                        >
                          Add to Cart
                        </Button>
                      )}
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Floating Cart Button */}
        <AnimatePresence>
          {cartCount > 0 && (
            <motion.button
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0, opacity: 0 }}
              data-testid="floating-cart-btn"
              onClick={() => setCartOpen(true)}
              className="fixed bottom-24 right-4 z-40 bg-purple-600 text-white px-4 py-3 rounded-full shadow-xl shadow-purple-600/40 flex items-center gap-2 hover:bg-purple-700 transition-colors"
            >
              <ShoppingCart className="w-5 h-5" />
              <span className="font-semibold">₹{cartTotal}</span>
              <span className="bg-white text-purple-600 text-xs font-bold w-5 h-5 rounded-full flex items-center justify-center">
                {cartCount}
              </span>
            </motion.button>
          )}
        </AnimatePresence>

        <BottomNav />
        
        {/* Sheets and Dialogs */}
        {renderCartSheet()}
        {renderProductDetailSheet()}
        {renderCheckoutDialog()}
        {renderOrderSuccessDialog()}
      </div>
    );
  }

  // Shop Home View (Categories + Top Products)
  return (
    <div className="min-h-screen bg-slate-50 pb-24">
      {/* Header */}
      <header className="sticky top-0 bg-white border-b border-slate-100 z-30">
        <div className="max-w-2xl mx-auto px-4 py-3 flex items-center gap-3">
          <button
            onClick={() => navigate(-1)}
            data-testid="back-btn"
            className="w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <h1 className="flex-1 text-lg font-bold text-slate-900">Shop</h1>
          <button
            onClick={() => setCartOpen(true)}
            data-testid="cart-btn-header"
            className="relative w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg"
          >
            <ShoppingCart className="w-5 h-5" />
            {cartCount > 0 && (
              <span className="absolute -top-1 -right-1 w-5 h-5 bg-purple-600 text-white text-xs font-bold rounded-full flex items-center justify-center">
                {cartCount}
              </span>
            )}
          </button>
          <button
            onClick={() => navigate('/store/orders')}
            data-testid="order-history-btn"
            className="w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg"
          >
            <Clock className="w-5 h-5" />
          </button>
        </div>

        {/* Search Bar */}
        <div className="max-w-2xl mx-auto px-4 pb-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input
              placeholder="Search products..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 h-10 rounded-xl bg-slate-50 border-slate-200"
              data-testid="search-input"
            />
          </div>
        </div>
      </header>

      <div className="max-w-2xl mx-auto p-4 space-y-6">
        {/* Categories - Hide when searching */}
        {!isSearching && (
          <section>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-base font-bold text-slate-800">Shop by Category</h2>
            </div>
            
            {isLoading ? (
              <div className="grid grid-cols-4 gap-3">
                {[1,2,3,4,5,6,7,8].map(i => (
                  <Skeleton key={i} className="aspect-square rounded-xl" />
                ))}
              </div>
            ) : categories.length === 0 ? (
              <div className="text-center py-8 text-slate-500">No categories available</div>
            ) : (
              <div className="grid grid-cols-4 gap-3">
                {categories.map((cat, index) => {
                  const Icon = getCategoryIcon(cat);
                  return (
                    <motion.button
                      key={cat}
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: index * 0.05 }}
                      onClick={() => setSelectedCategory(cat)}
                      data-testid={`category-${cat.toLowerCase().replace(/\s/g, '-')}`}
                      className="flex flex-col items-center gap-2 p-3 bg-white rounded-xl border border-slate-100 shadow-sm hover:shadow-md hover:border-purple-200 transition-all active:scale-95"
                    >
                      <div className="w-12 h-12 bg-purple-50 rounded-xl flex items-center justify-center">
                        <Icon className="w-6 h-6 text-purple-600" />
                      </div>
                      <span className="text-xs font-medium text-slate-700 text-center line-clamp-1">{cat}</span>
                    </motion.button>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* Products */}
        {displayProducts.length > 0 && (
          <section>
            <h2 className="text-base font-bold text-slate-800 mb-3">
              {isSearching ? `Results for "${searchQuery}"` : 'Top Products'}
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {displayProducts.map((product, index) => (
                <motion.div
                  key={product.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  data-testid={`top-product-${product.id}`}
                  className="bg-white rounded-xl overflow-hidden border border-slate-100 shadow-sm"
                >
                  <div 
                    onClick={() => openProductDetail(product)}
                    className="aspect-[4/3] cursor-pointer overflow-hidden"
                  >
                    <LazyImage src={product.image_url} alt={product.name} className="w-full h-full" />
                  </div>
                  <div className="p-2.5">
                    <h3 
                      onClick={() => openProductDetail(product)}
                      className="font-medium text-slate-900 text-xs line-clamp-2 cursor-pointer hover:text-purple-600 min-h-[32px]"
                    >
                      {product.name}
                    </h3>
                    <p className="text-base font-bold text-purple-600 mt-1">₹{product.price}</p>
                    <Button
                      size="sm"
                      onClick={() => addToCart(product, 1)}
                      disabled={product.stock <= 0}
                      className="w-full mt-2 h-7 bg-purple-600 hover:bg-purple-700 text-[11px] rounded-lg"
                    >
                      Add to Cart
                    </Button>
                  </div>
                </motion.div>
              ))}
            </div>
          </section>
        )}

        {/* Minimum Order Note */}
        {minOrderValue > 0 && (
          <div className="p-3 bg-amber-50 rounded-xl border border-amber-100">
            <p className="text-sm text-amber-700 text-center">
              Minimum order: <strong>₹{minOrderValue}</strong>
            </p>
          </div>
        )}
      </div>

      <BottomNav />

      {/* Sheets and Dialogs */}
      {renderCartSheet()}
      {renderProductDetailSheet()}
      {renderCheckoutDialog()}
      {renderOrderSuccessDialog()}
    </div>
  );

  function renderCartSheet() {
    return (
      <Sheet open={cartOpen} onOpenChange={setCartOpen}>
        <SheetContent side="bottom" className="rounded-t-3xl max-h-[70vh] p-0 z-[200000]">
          {/* Header */}
          <div className="sticky top-0 bg-white px-4 pt-4 pb-3 border-b border-slate-100 rounded-t-3xl">
            <div className="w-10 h-1 bg-slate-200 rounded-full mx-auto mb-3" />
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <ShoppingCart className="w-5 h-5" /> Cart
              </h2>
              <span className="text-sm text-slate-500">{cartCount} item(s)</span>
            </div>
          </div>
          
          {cartItems.length > 0 ? (
            <div className="flex flex-col">
              {/* Cart Items - Scrollable */}
              <div className="overflow-y-auto px-4 py-3 space-y-2" style={{ maxHeight: '30vh' }}>
                {cartItems.map((item) => (
                  <div key={item.product.id} className="flex items-center gap-2 p-2 bg-slate-50 rounded-xl">
                    <LazyImage
                      src={item.product.image_url}
                      alt={item.product.name}
                      className="w-12 h-12 rounded-lg shrink-0"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-900 text-xs line-clamp-1">{item.product.name}</p>
                      <p className="text-purple-600 font-bold text-sm">₹{item.product.price * item.quantity}</p>
                    </div>
                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        onClick={() => updateQuantity(item.product.id, -1)}
                        className="w-6 h-6 rounded bg-white border flex items-center justify-center"
                      >
                        <Minus className="w-3 h-3" />
                      </button>
                      <span className="w-5 text-center font-medium text-xs">{item.quantity}</span>
                      <button
                        onClick={() => updateQuantity(item.product.id, 1)}
                        className="w-6 h-6 rounded bg-white border flex items-center justify-center"
                      >
                        <Plus className="w-3 h-3" />
                      </button>
                      <button
                        onClick={() => removeFromCart(item.product.id)}
                        className="w-6 h-6 rounded bg-red-50 text-red-500 flex items-center justify-center ml-1"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
              
              {/* Footer with Checkout - Always visible */}
              <div className="bg-white border-t border-slate-100 px-4 py-4 space-y-3">
                {/* Summary */}
                <div className="flex justify-between items-center text-sm">
                  <span className="text-slate-500">Subtotal ({cartCount} items)</span>
                  <span className="font-bold text-lg">₹{cartTotal}</span>
                </div>
                
                {/* Minimum Order Message */}
                {minOrderValue > 0 && (
                  <div className={`p-2 rounded-lg text-xs text-center ${
                    canCheckout 
                      ? 'bg-emerald-50 text-emerald-700' 
                      : 'bg-amber-50 text-amber-700'
                  }`}>
                    {canCheckout ? (
                      <>✓ Minimum ₹{minOrderValue} met</>
                    ) : (
                      <>Minimum ₹{minOrderValue} • Add ₹{amountNeeded} more</>
                    )}
                  </div>
                )}

                {/* Checkout Button - Full Width */}
                <Button
                  data-testid="proceed-checkout-btn"
                  onClick={handleCheckout}
                  disabled={!canCheckout}
                  className={`w-full h-12 rounded-xl font-semibold text-base ${
                    canCheckout 
                      ? 'bg-purple-600 hover:bg-purple-700' 
                      : 'bg-slate-300 cursor-not-allowed'
                  }`}
                >
                  Proceed to Checkout
                </Button>
              </div>
            </div>
          ) : (
            <div className="py-12 text-center px-4">
              <ShoppingCart className="w-12 h-12 mx-auto text-slate-300 mb-3" />
              <p className="text-slate-500 text-sm">Your cart is empty</p>
            </div>
          )}
        </SheetContent>
      </Sheet>
    );
  }

  function renderProductDetailSheet() {
    return (
      <Sheet open={detailOpen} onOpenChange={setDetailOpen}>
        <SheetContent side="bottom" className="rounded-t-3xl max-h-[70vh] pb-24">
          {selectedProduct && (
            <div className="space-y-3">
              <div className="w-10 h-1 bg-slate-200 rounded-full mx-auto" />
              
              <div className="flex gap-3">
                <LazyImage
                  src={selectedProduct.image_url}
                  alt={selectedProduct.name}
                  className="w-20 h-20 rounded-xl shrink-0"
                />
                <div className="flex-1 min-w-0">
                  <h2 className="text-base font-bold text-slate-900 line-clamp-2">{selectedProduct.name}</h2>
                  <p className="text-xl font-bold text-purple-600 mt-1">₹{selectedProduct.price}</p>
                  {selectedProduct.stock > 0 ? (
                    <Badge variant="secondary" className="mt-1 bg-emerald-50 text-emerald-700 text-xs">
                      {selectedProduct.stock} in stock
                    </Badge>
                  ) : (
                    <Badge variant="destructive" className="mt-1 text-xs">Out of stock</Badge>
                  )}
                </div>
              </div>
              
              {selectedProduct.description && (
                <p className="text-slate-500 text-sm line-clamp-2">
                  {selectedProduct.description}
                </p>
              )}
              
              {selectedProduct.stock > 0 && (
                <>
                  <div className="flex items-center justify-center gap-4 py-2 bg-slate-50 rounded-xl">
                    <button
                      onClick={() => setDetailQuantity(Math.max(1, detailQuantity - 1))}
                      className="w-9 h-9 rounded-full bg-white border border-slate-200 flex items-center justify-center"
                    >
                      <Minus className="w-4 h-4" />
                    </button>
                    <span className="text-xl font-bold w-10 text-center">{detailQuantity}</span>
                    <button
                      onClick={() => setDetailQuantity(Math.min(selectedProduct.stock, detailQuantity + 1))}
                      className="w-9 h-9 rounded-full bg-white border border-slate-200 flex items-center justify-center"
                    >
                      <Plus className="w-4 h-4" />
                    </button>
                  </div>
                  
                  <Button
                    data-testid="add-to-cart-detail-btn"
                    onClick={addFromDetail}
                    className="w-full h-11 bg-purple-600 hover:bg-purple-700 text-white rounded-xl font-semibold"
                  >
                    <ShoppingCart className="w-5 h-5 mr-2" />
                    Add to Cart - ₹{selectedProduct.price * detailQuantity}
                  </Button>
                </>
              )}
            </div>
          )}
        </SheetContent>
      </Sheet>
    );
  }

  function renderCheckoutDialog() {
    return (
      <Dialog open={checkoutOpen} onOpenChange={setCheckoutOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Checkout</DialogTitle>
            <DialogDescription>Complete your order</DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            {/* Order Summary */}
            <div className="bg-slate-50 rounded-xl p-4 space-y-2">
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-600">Subtotal</span>
                <span className="font-medium">{cartCount} items</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-600">Amount</span>
                <span className="font-semibold">₹{cartTotal}</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-slate-600">Delivery</span>
                <span className={deliveryCharge ? 'font-medium' : 'text-emerald-600 font-medium'}>{deliveryCharge ? `₹${deliveryCharge}` : 'FREE'}</span>
              </div>
              <div className="flex justify-between items-center pt-2 border-t">
                <span className="font-semibold">Total</span>
                <span className="text-xl font-bold text-purple-600" data-testid="checkout-total">₹{payableTotal}</span>
              </div>
            </div>

            {/* Payment method */}
            <div className="space-y-2" data-testid="payment-method-options">
              <p className="text-sm font-semibold text-slate-700">Payment method</p>
              {[['cod', 'Cash on Delivery', methods.cod], ['razorpay', 'Pay Online (UPI, Card, Netbanking)', methods.razorpay], ['upi', 'Direct UPI transfer', methods.upi]].filter(([, , enabled]) => enabled).map(([value, label]) => (
                <button
                  key={value}
                  data-testid={`payment-method-${value}`}
                  onClick={() => setPaymentMethod(value)}
                  className={`w-full text-left px-4 py-3 rounded-xl border transition-colors ${paymentMethod === value ? 'border-purple-500 bg-purple-50 text-purple-800' : 'border-slate-200 hover:border-slate-300'}`}
                >
                  <span className="text-sm font-medium">{label}</span>
                </button>
              ))}
              {!methods.cod && !methods.razorpay && !methods.upi && (
                <p className="text-sm text-amber-700" data-testid="no-payment-method">This shop has not enabled any payment method yet.</p>
              )}
            </div>
            
            {/* Payment Info */}
            {paymentMethod === 'upi' && upiSettings.enabled && (upiSettings.qrUrl || upiSettings.id) && (
              <div className="bg-purple-50 rounded-xl p-4 space-y-3">
                <p className="font-medium text-purple-900 text-center">Pay via UPI</p>
                {upiSettings.qrUrl && (
                  <img 
                    src={upiSettings.qrUrl.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${upiSettings.qrUrl}` : upiSettings.qrUrl}
                    alt="UPI QR Code"
                    className="w-40 h-40 mx-auto bg-white p-2 rounded-lg"
                  />
                )}
                {upiSettings.id && (
                  <p className="text-center text-sm text-purple-700">
                    UPI ID: <strong>{upiSettings.id}</strong>
                  </p>
                )}
              </div>
            )}
          </div>
          
          <DialogFooter className="flex-col gap-2">
            <Button
              data-testid="place-order-btn"
              onClick={handlePlaceOrder}
              disabled={isOrdering || !canCheckout || (!methods.cod && !methods.razorpay && !methods.upi)}
              className="w-full h-12 bg-purple-600 hover:bg-purple-700"
            >
              {isOrdering ? 'Placing Order...' : paymentMethod === 'razorpay' ? `Pay ₹${payableTotal}` : 'Place Order'}
            </Button>
            <p className="text-xs text-slate-400 text-center">🔒 Secure Checkout</p>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    );
  }

  function renderOrderSuccessDialog() {
    return (
      <Dialog open={orderSuccess} onOpenChange={setOrderSuccess}>
        <DialogContent className="sm:max-w-md">
          <div className="text-center py-6">
            <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Check className="w-8 h-8 text-emerald-600" />
            </div>
            <h2 className="text-xl font-semibold text-slate-900 mb-2">Order Placed Successfully!</h2>
            {currentOrder && (
              <p className="text-sm text-slate-500 mb-2">Order ID: {currentOrder.id?.slice(0, 8).toUpperCase()}</p>
            )}
            <p className="text-slate-500 text-sm mb-4">
              We have received your order. You will be notified when it is confirmed.
            </p>
            {currentOrder && (
              <div className="flex justify-center gap-2 mb-4 text-xs">
                <span className="px-3 py-1 rounded-full bg-slate-100 text-slate-700 capitalize" data-testid="success-order-status">Order: {(currentOrder.order_status || currentOrder.status || '').replace(/_/g, ' ')}</span>
                <span className="px-3 py-1 rounded-full bg-amber-50 text-amber-800 uppercase" data-testid="success-payment-status">Payment: {currentOrder.payment_status || 'pending'}</span>
              </div>
            )}
            
            {currentOrder?.payment_method === 'upi' && upiSettings.enabled && (
              <div className="bg-purple-50 rounded-xl p-4 mb-4 space-y-2 text-left">
                <p className="font-medium text-purple-900 text-center">Amount: ₹{currentOrder.total}</p>
                {upiSettings.qrUrl && (
                  <img 
                    src={upiSettings.qrUrl.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${upiSettings.qrUrl}` : upiSettings.qrUrl}
                    alt="UPI QR Code"
                    className="w-32 h-32 mx-auto bg-white p-2 rounded-lg"
                  />
                )}
                {upiSettings.id && <p className="text-sm text-center">UPI: {upiSettings.id}</p>}
                <Input
                  data-testid="upi-reference-input"
                  placeholder="UPI reference number"
                  value={upiReference}
                  onChange={(e) => setUpiReference(e.target.value)}
                />
                <Button variant="outline" className="w-full" data-testid="submit-upi-reference" onClick={submitUpiReference}>
                  Submit payment reference
                </Button>
              </div>
            )}
          </div>
          
          <DialogFooter className="flex-col gap-2">
            <Button
              onClick={() => navigate('/store/orders')}
              data-testid="view-order-btn"
              className="w-full bg-purple-600 hover:bg-purple-700"
            >
              View Order
            </Button>
            {currentOrder?.payment_method === 'razorpay' && currentOrder?.payment_status !== 'paid' && (
              <Button variant="outline" className="w-full" data-testid="retry-online-payment" onClick={() => payOnline(currentOrder)}>
                Retry online payment
              </Button>
            )}
            <Button
              variant="ghost"
              onClick={() => setOrderSuccess(false)}
              className="w-full"
            >
              Continue Shopping
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    );
  }
};

export default ShopPage;
