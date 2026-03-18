import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  ShoppingBag,
  ShoppingCart,
  Image,
  Plus,
  Minus,
  Trash2,
  Check
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ShopPage = () => {
  const navigate = useNavigate();
  const { getAuthHeaders, user } = useAuth();
  const [isLoading, setIsLoading] = useState(true);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [minOrderValue, setMinOrderValue] = useState(500);
  
  // Cart state
  const [cart, setCart] = useState({});
  const [cartOpen, setCartOpen] = useState(false);
  const [isOrdering, setIsOrdering] = useState(false);
  const [orderSuccess, setOrderSuccess] = useState(false);

  useEffect(() => {
    fetchProducts();
    fetchConfig();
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

  const fetchConfig = async () => {
    try {
      const response = await axios.get(`${API}/config/public`);
      setMinOrderValue(response.data.min_product_order_value || 500);
    } catch (error) {
      console.error('Error fetching config:', error);
    }
  };

  const filteredProducts = selectedCategory === 'All' 
    ? products 
    : products.filter(p => p.category === selectedCategory);

  const addToCart = (product) => {
    if (product.stock <= 0) {
      toast.error('Product out of stock');
      return;
    }
    setCart(prev => {
      const currentQty = prev[product.id]?.quantity || 0;
      if (currentQty >= product.stock) {
        toast.error('Maximum stock reached');
        return prev;
      }
      return {
        ...prev,
        [product.id]: {
          product,
          quantity: currentQty + 1
        }
      };
    });
    toast.success(`${product.name} added to cart`);
  };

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
      return {
        ...prev,
        [productId]: { ...item, quantity: newQty }
      };
    });
  };

  const removeFromCart = (productId) => {
    setCart(prev => {
      const { [productId]: _, ...rest } = prev;
      return rest;
    });
  };

  const cartItems = Object.values(cart);
  const cartTotal = cartItems.reduce((sum, item) => sum + (item.product.price * item.quantity), 0);
  const cartCount = cartItems.reduce((sum, item) => sum + item.quantity, 0);
  const canCheckout = minOrderValue === 0 || cartTotal >= minOrderValue;

  const handleCheckout = async () => {
    if (!canCheckout) {
      toast.error(`Minimum order value is ₹${minOrderValue}`);
      return;
    }

    setIsOrdering(true);
    try {
      await axios.post(`${API}/orders`, {
        items: cartItems.map(item => ({
          product_id: item.product.id,
          quantity: item.quantity
        })),
        with_booking: false,
        notes: ''
      }, {
        headers: getAuthHeaders()
      });
      
      setCart({});
      setOrderSuccess(true);
    } catch (error) {
      console.error('Order error:', error);
      toast.error(error.response?.data?.detail || 'Failed to place order');
    }
    setIsOrdering(false);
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
          {/* Cart Button */}
          <Button
            data-testid="cart-btn"
            onClick={() => setCartOpen(true)}
            variant="outline"
            className="relative rounded-full"
          >
            <ShoppingCart className="w-5 h-5" />
            {cartCount > 0 && (
              <span className="absolute -top-2 -right-2 bg-emerald-600 text-white text-xs w-5 h-5 rounded-full flex items-center justify-center">
                {cartCount}
              </span>
            )}
          </Button>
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
                      src={product.image_url.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${product.image_url}` : product.image_url} 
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
                      <span className="text-xs text-emerald-600">In Stock ({product.stock})</span>
                    ) : (
                      <span className="text-xs text-red-500">Out of Stock</span>
                    )}
                  </div>
                  
                  {cart[product.id] ? (
                    <div className="flex items-center justify-between mt-3 bg-emerald-50 rounded-lg p-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => updateQuantity(product.id, -1)}
                        className="h-8 w-8 p-0"
                      >
                        <Minus className="w-4 h-4" />
                      </Button>
                      <span className="font-medium text-emerald-700">{cart[product.id].quantity}</span>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => updateQuantity(product.id, 1)}
                        className="h-8 w-8 p-0"
                      >
                        <Plus className="w-4 h-4" />
                      </Button>
                    </div>
                  ) : (
                    <Button
                      data-testid={`add-${product.id}-btn`}
                      onClick={() => addToCart(product)}
                      disabled={product.stock === 0}
                      className="w-full mt-3 bg-emerald-600 hover:bg-emerald-700 rounded-lg"
                      size="sm"
                    >
                      <Plus className="w-4 h-4 mr-2" /> Add to Cart
                    </Button>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        )}

        {/* Min Order Note */}
        {minOrderValue > 0 && (
          <div className="mt-8 p-4 bg-amber-50 rounded-xl border border-amber-100">
            <p className="text-sm text-amber-700 text-center">
              ⚠️ Minimum order value for product-only orders: <strong>₹{minOrderValue}</strong>
            </p>
          </div>
        )}
      </div>

      {/* Cart Dialog */}
      <Dialog open={cartOpen} onOpenChange={setCartOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Your Cart</DialogTitle>
            <DialogDescription>
              {cartItems.length === 0 ? 'Your cart is empty' : `${cartCount} item(s) in cart`}
            </DialogDescription>
          </DialogHeader>
          
          {cartItems.length > 0 ? (
            <div className="space-y-4 py-4 max-h-64 overflow-y-auto">
              {cartItems.map((item) => (
                <div key={item.product.id} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                  <div className="w-12 h-12 bg-slate-200 rounded-lg flex items-center justify-center overflow-hidden flex-shrink-0">
                    {item.product.image_url ? (
                      <img 
                        src={item.product.image_url.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${item.product.image_url}` : item.product.image_url}
                        alt={item.product.name}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <Image className="w-6 h-6 text-slate-400" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-slate-900 text-sm truncate">{item.product.name}</p>
                    <p className="text-emerald-600 font-medium">₹{item.product.price} × {item.quantity}</p>
                  </div>
                  <div className="flex items-center gap-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => updateQuantity(item.product.id, -1)}
                      className="h-7 w-7 p-0"
                    >
                      <Minus className="w-3 h-3" />
                    </Button>
                    <span className="w-6 text-center text-sm">{item.quantity}</span>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => updateQuantity(item.product.id, 1)}
                      className="h-7 w-7 p-0"
                    >
                      <Plus className="w-3 h-3" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => removeFromCart(item.product.id)}
                      className="h-7 w-7 p-0 text-red-500"
                    >
                      <Trash2 className="w-3 h-3" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="py-8 text-center text-slate-500">
              <ShoppingCart className="w-12 h-12 mx-auto text-slate-300 mb-2" />
              <p>Add some products to get started</p>
            </div>
          )}
          
          {cartItems.length > 0 && (
            <>
              <div className="border-t border-slate-200 pt-4">
                <div className="flex justify-between items-center mb-2">
                  <span className="font-medium text-slate-700">Subtotal</span>
                  <span className="font-bold text-lg">₹{cartTotal}</span>
                </div>
                {!canCheckout && (
                  <p className="text-sm text-red-500 mb-2">
                    Add ₹{minOrderValue - cartTotal} more to meet minimum order value
                  </p>
                )}
              </div>
              
              <DialogFooter>
                <Button variant="outline" onClick={() => setCartOpen(false)}>
                  Continue Shopping
                </Button>
                <Button
                  data-testid="checkout-btn"
                  onClick={handleCheckout}
                  disabled={isOrdering || !canCheckout}
                  className="bg-emerald-600 hover:bg-emerald-700"
                >
                  {isOrdering ? 'Placing Order...' : 'Place Order'}
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>

      {/* Order Success Dialog */}
      <Dialog open={orderSuccess} onOpenChange={setOrderSuccess}>
        <DialogContent className="sm:max-w-md">
          <div className="text-center py-8">
            <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Check className="w-8 h-8 text-emerald-600" />
            </div>
            <h2 className="text-xl font-semibold text-slate-900 mb-2">Order Placed!</h2>
            <p className="text-slate-500">
              Your order has been placed successfully. We'll notify you when it's ready.
            </p>
          </div>
          <DialogFooter>
            <Button
              onClick={() => {
                setOrderSuccess(false);
                setCartOpen(false);
              }}
              className="w-full bg-emerald-600 hover:bg-emerald-700"
            >
              Continue Shopping
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ShopPage;
