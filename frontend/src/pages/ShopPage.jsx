import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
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
  ClipboardList,
  Clock
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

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
          <Package className="w-12 h-12 text-slate-300" />
        </div>
      )}
    </div>
  );
};

const ShopPage = () => {
  const navigate = useNavigate();
  const { getAuthHeaders } = useAuth();
  const [isLoading, setIsLoading] = useState(true);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [minOrderValue, setMinOrderValue] = useState(500);
  const [upiSettings, setUpiSettings] = useState({});
  
  // Product detail
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailQuantity, setDetailQuantity] = useState(1);
  
  // Cart state
  const [cart, setCart] = useState({});
  const [cartOpen, setCartOpen] = useState(false);
  const [isOrdering, setIsOrdering] = useState(false);
  
  // Checkout
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [orderSuccess, setOrderSuccess] = useState(false);
  const [currentOrder, setCurrentOrder] = useState(null);
  
  // My Orders
  const [showOrders, setShowOrders] = useState(false);
  const [myOrders, setMyOrders] = useState([]);
  const [loadingOrders, setLoadingOrders] = useState(false);

  useEffect(() => {
    fetchProducts();
    fetchConfig();
    fetchMyOrders();
  }, []);

  const fetchProducts = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
      const cats = ['All', ...new Set(response.data.map(p => p.category).filter(Boolean))];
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
      setUpiSettings({
        enabled: response.data.upi_enabled,
        id: response.data.upi_id,
        number: response.data.upi_number,
        qrUrl: response.data.upi_qr_url
      });
    } catch (error) {
      console.error('Error fetching config:', error);
    }
  };

  const fetchMyOrders = async () => {
    setLoadingOrders(true);
    try {
      const response = await axios.get(`${API}/orders`, { headers: getAuthHeaders() });
      setMyOrders(response.data);
    } catch (error) {
      console.error('Error fetching orders:', error);
    }
    setLoadingOrders(false);
  };

  const filteredProducts = selectedCategory === 'All' 
    ? products 
    : products.filter(p => p.category === selectedCategory);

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
  const cartCount = cartItems.reduce((sum, item) => sum + item.quantity, 0);
  const canCheckout = minOrderValue === 0 || cartTotal >= minOrderValue;

  const handleCheckout = () => {
    if (!canCheckout) {
      toast.error(`Minimum order: ₹${minOrderValue}`);
      return;
    }
    setCartOpen(false);
    setCheckoutOpen(true);
  };

  const handlePlaceOrder = async () => {
    setIsOrdering(true);
    try {
      const response = await axios.post(`${API}/orders`, {
        items: cartItems.map(item => ({
          product_id: item.product.id,
          quantity: item.quantity
        })),
        with_booking: false,
        notes: ''
      }, { headers: getAuthHeaders() });
      
      setCurrentOrder(response.data);
      setCart({});
      setCheckoutOpen(false);
      setOrderSuccess(true);
      fetchMyOrders();
    } catch (error) {
      console.error('Order error:', error);
      toast.error(error.response?.data?.detail || 'Order failed');
    }
    setIsOrdering(false);
  };

  const markAsPaid = async () => {
    if (!currentOrder) return;
    try {
      await axios.patch(`${API}/orders/${currentOrder.id}/mark-paid`, {}, {
        headers: getAuthHeaders()
      });
      toast.success('Payment marked! Admin will verify shortly.');
      setOrderSuccess(false);
    } catch (error) {
      toast.error('Failed to update payment status');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/95 backdrop-blur-lg border-b border-slate-100 z-30">
        <div className="max-w-4xl mx-auto px-4 py-3 flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => navigate('/')}
            className="text-slate-600 shrink-0"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className="w-9 h-9 bg-purple-600 rounded-xl flex items-center justify-center shadow-lg shadow-purple-600/30 shrink-0">
              <ShoppingBag className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-lg font-bold text-slate-900 truncate">Shop</h1>
          </div>
          <button
            data-testid="my-orders-toggle-btn"
            onClick={() => setShowOrders(!showOrders)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium transition-all ${
              showOrders ? 'bg-purple-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <ClipboardList className="w-4 h-4" />
            {showOrders ? 'Shop' : 'My Orders'}
          </button>
        </div>
      </header>

      {/* Floating Cart Button */}
      <AnimatePresence>
        {cartCount > 0 && (
          <motion.button
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0, opacity: 0 }}
            data-testid="floating-cart-btn"
            onClick={() => setCartOpen(true)}
            className="fixed bottom-6 right-6 z-40 bg-purple-600 text-white px-5 py-3 rounded-full shadow-xl shadow-purple-600/40 flex items-center gap-2 hover:bg-purple-700 transition-colors"
          >
            <ShoppingCart className="w-5 h-5" />
            <span className="font-semibold">₹{cartTotal}</span>
            <span className="bg-white text-purple-600 text-xs font-bold w-5 h-5 rounded-full flex items-center justify-center">
              {cartCount}
            </span>
          </motion.button>
        )}
      </AnimatePresence>

      <div className="max-w-4xl mx-auto p-4">
        {showOrders ? (
          /* My Orders View */
          <div className="space-y-4">
            <h2 className="font-heading text-lg font-semibold text-slate-900">My Orders</h2>
            {loadingOrders ? (
              <div className="text-center py-12 text-slate-500">Loading orders...</div>
            ) : myOrders.length === 0 ? (
              <div className="text-center py-12">
                <Package className="w-16 h-16 mx-auto text-slate-300 mb-4" />
                <h3 className="text-lg font-medium text-slate-600 mb-2">No orders yet</h3>
                <p className="text-sm text-slate-400 mb-4">Your product orders will appear here</p>
                <Button
                  data-testid="start-shopping-btn"
                  onClick={() => setShowOrders(false)}
                  className="bg-purple-600 hover:bg-purple-700 rounded-full"
                >
                  Start Shopping
                </Button>
              </div>
            ) : (
              myOrders.map((order) => (
                <motion.div
                  key={order.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`my-order-${order.id}`}
                  className="bg-white rounded-2xl p-4 border border-slate-100 shadow-sm"
                >
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Badge className={`capitalize ${
                        order.status === 'delivered' ? 'bg-emerald-100 text-emerald-700' :
                        order.status === 'shipped' ? 'bg-sky-100 text-sky-700' :
                        order.status === 'confirmed' ? 'bg-blue-100 text-blue-700' :
                        order.status === 'cancelled' ? 'bg-red-100 text-red-700' :
                        'bg-amber-100 text-amber-700'
                      }`}>
                        {order.status}
                      </Badge>
                      {order.payment_status && order.payment_status !== 'pending' && (
                        <Badge className={`capitalize text-xs ${
                          order.payment_status === 'paid' ? 'bg-emerald-50 text-emerald-600' :
                          order.payment_status === 'pending_verification' ? 'bg-amber-50 text-amber-600' :
                          'bg-slate-50 text-slate-600'
                        }`}>
                          {order.payment_status === 'pending_verification' ? 'Verifying' : order.payment_status}
                        </Badge>
                      )}
                    </div>
                    <p className="text-xl font-bold text-purple-600">₹{order.total}</p>
                  </div>
                  
                  <div className="space-y-1">
                    {order.items?.map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between text-sm">
                        <span className="text-slate-700">{item.name} x{item.quantity}</span>
                        <span className="text-slate-500">₹{item.subtotal}</span>
                      </div>
                    ))}
                  </div>
                  
                  <div className="mt-3 pt-3 border-t border-slate-100 flex items-center justify-between">
                    <p className="text-xs text-slate-400">
                      <Clock className="w-3 h-3 inline mr-1" />
                      {new Date(order.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                    </p>
                    {order.payment_status === 'pending' && upiSettings.enabled && (
                      <Button
                        size="sm"
                        data-testid={`mark-paid-${order.id}-btn`}
                        onClick={async () => {
                          try {
                            await axios.patch(`${API}/orders/${order.id}/mark-paid`, {}, { headers: getAuthHeaders() });
                            toast.success('Payment marked! Admin will verify.');
                            fetchMyOrders();
                          } catch (e) {
                            toast.error('Failed to update');
                          }
                        }}
                        className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full text-xs"
                      >
                        <Check className="w-3 h-3 mr-1" /> I Have Paid
                      </Button>
                    )}
                  </div>
                </motion.div>
              ))
            )}
          </div>
        ) : (
          /* Shop Products View */
          <div>
        {/* Categories */}
        {categories.length > 1 && (
          <div className="flex gap-2 mb-4 overflow-x-auto pb-2 -mx-4 px-4 scrollbar-hide">
            {categories.map((cat) => (
              <button
                key={cat}
                data-testid={`category-${cat.toLowerCase()}-btn`}
                onClick={() => setSelectedCategory(cat)}
                className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-all ${
                  selectedCategory === cat
                    ? 'bg-purple-600 text-white shadow-lg shadow-purple-600/30'
                    : 'bg-white text-slate-600 border border-slate-200'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        )}

        {/* Products Grid */}
        {isLoading ? (
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-white rounded-2xl overflow-hidden border border-slate-100">
                <Skeleton className="aspect-square" />
                <div className="p-3 space-y-2">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="h-3 w-1/2" />
                </div>
              </div>
            ))}
          </div>
        ) : filteredProducts.length === 0 ? (
          <div className="text-center py-16">
            <Package className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <h2 className="text-lg font-medium text-slate-600">No products available</h2>
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {filteredProducts.map((product, index) => (
              <motion.div
                key={product.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05, duration: 0.3 }}
                data-testid={`product-card-${product.id}`}
                onClick={() => openProductDetail(product)}
                className="bg-white rounded-2xl overflow-hidden border border-slate-100 shadow-sm hover:shadow-lg transition-all cursor-pointer active:scale-[0.98]"
              >
                <LazyImage
                  src={product.image_url}
                  alt={product.name}
                  className="aspect-square"
                />
                <div className="p-3">
                  <h3 className="font-medium text-slate-900 text-sm line-clamp-1">{product.name}</h3>
                  <div className="flex items-center justify-between mt-2">
                    <span className="font-bold text-purple-600">₹{product.price}</span>
                    {product.stock > 0 ? (
                      <span className="text-xs text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full">In Stock</span>
                    ) : (
                      <span className="text-xs text-red-500">Out</span>
                    )}
                  </div>
                  {cart[product.id] && (
                    <div className="mt-2 flex items-center justify-center gap-2 bg-purple-50 rounded-lg py-1">
                      <Check className="w-4 h-4 text-purple-600" />
                      <span className="text-sm text-purple-700 font-medium">{cart[product.id].quantity} in cart</span>
                    </div>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        )}

        {/* Min Order Note */}
        {minOrderValue > 0 && (
          <div className="mt-6 p-3 bg-amber-50 rounded-xl border border-amber-100">
            <p className="text-sm text-amber-700 text-center">
              Minimum order: <strong>₹{minOrderValue}</strong>
            </p>
          </div>
        )}
          </div>
        )}
      </div>

      {/* Product Detail Sheet */}
      <Sheet open={detailOpen} onOpenChange={setDetailOpen}>
        <SheetContent side="bottom" className="rounded-t-3xl max-h-[85vh]">
          {selectedProduct && (
            <div className="space-y-4">
              <div className="w-12 h-1 bg-slate-200 rounded-full mx-auto" />
              
              <div className="flex gap-4">
                <LazyImage
                  src={selectedProduct.image_url}
                  alt={selectedProduct.name}
                  className="w-28 h-28 rounded-xl shrink-0"
                />
                <div className="flex-1 min-w-0">
                  <h2 className="font-heading text-xl font-bold text-slate-900">{selectedProduct.name}</h2>
                  <p className="text-2xl font-bold text-purple-600 mt-1">₹{selectedProduct.price}</p>
                  {selectedProduct.stock > 0 ? (
                    <Badge variant="secondary" className="mt-2 bg-emerald-50 text-emerald-700">
                      {selectedProduct.stock} in stock
                    </Badge>
                  ) : (
                    <Badge variant="destructive" className="mt-2">Out of stock</Badge>
                  )}
                </div>
              </div>
              
              <p className="text-slate-600 text-sm leading-relaxed">
                {selectedProduct.description || 'No description available'}
              </p>
              
              {selectedProduct.stock > 0 && (
                <>
                  <div className="flex items-center justify-center gap-4 py-3 bg-slate-50 rounded-xl">
                    <button
                      onClick={() => setDetailQuantity(Math.max(1, detailQuantity - 1))}
                      className="w-10 h-10 rounded-full bg-white border border-slate-200 flex items-center justify-center"
                    >
                      <Minus className="w-5 h-5" />
                    </button>
                    <span className="text-2xl font-bold w-12 text-center">{detailQuantity}</span>
                    <button
                      onClick={() => setDetailQuantity(Math.min(selectedProduct.stock, detailQuantity + 1))}
                      className="w-10 h-10 rounded-full bg-white border border-slate-200 flex items-center justify-center"
                    >
                      <Plus className="w-5 h-5" />
                    </button>
                  </div>
                  
                  <Button
                    data-testid="add-to-cart-detail-btn"
                    onClick={addFromDetail}
                    className="w-full h-14 bg-purple-600 hover:bg-purple-700 text-white rounded-2xl text-lg font-semibold"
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

      {/* Cart Sheet */}
      <Sheet open={cartOpen} onOpenChange={setCartOpen}>
        <SheetContent side="bottom" className="rounded-t-3xl max-h-[85vh]">
          <SheetHeader>
            <SheetTitle className="flex items-center gap-2">
              <ShoppingCart className="w-5 h-5" /> Your Cart
            </SheetTitle>
            <SheetDescription>
              {cartItems.length === 0 ? 'Your cart is empty' : `${cartCount} item(s)`}
            </SheetDescription>
          </SheetHeader>
          
          {cartItems.length > 0 ? (
            <div className="mt-4 space-y-4">
              <div className="space-y-3 max-h-[40vh] overflow-y-auto">
                {cartItems.map((item) => (
                  <div key={item.product.id} className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl">
                    <LazyImage
                      src={item.product.image_url}
                      alt={item.product.name}
                      className="w-16 h-16 rounded-lg shrink-0"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-900 text-sm truncate">{item.product.name}</p>
                      <p className="text-purple-600 font-semibold">₹{item.product.price * item.quantity}</p>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => updateQuantity(item.product.id, -1)}
                        className="w-8 h-8 rounded-full bg-white border flex items-center justify-center"
                      >
                        <Minus className="w-4 h-4" />
                      </button>
                      <span className="w-8 text-center font-medium">{item.quantity}</span>
                      <button
                        onClick={() => updateQuantity(item.product.id, 1)}
                        className="w-8 h-8 rounded-full bg-white border flex items-center justify-center"
                      >
                        <Plus className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => removeFromCart(item.product.id)}
                        className="w-8 h-8 rounded-full bg-red-50 text-red-500 flex items-center justify-center ml-1"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
              
              <div className="border-t pt-4">
                <div className="flex justify-between items-center mb-4">
                  <span className="font-medium text-slate-700">Total</span>
                  <span className="text-2xl font-bold text-purple-600">₹{cartTotal}</span>
                </div>
                {!canCheckout && (
                  <p className="text-sm text-red-500 text-center mb-3">
                    Add ₹{minOrderValue - cartTotal} more to checkout
                  </p>
                )}
                <Button
                  data-testid="checkout-btn"
                  onClick={handleCheckout}
                  disabled={!canCheckout}
                  className="w-full h-14 bg-purple-600 hover:bg-purple-700 rounded-2xl text-lg font-semibold"
                >
                  <CreditCard className="w-5 h-5 mr-2" /> Checkout
                </Button>
              </div>
            </div>
          ) : (
            <div className="py-12 text-center">
              <ShoppingCart className="w-16 h-16 mx-auto text-slate-300 mb-4" />
              <p className="text-slate-500">Add products to get started</p>
            </div>
          )}
        </SheetContent>
      </Sheet>

      {/* Checkout Dialog */}
      <Dialog open={checkoutOpen} onOpenChange={setCheckoutOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Checkout</DialogTitle>
            <DialogDescription>Complete your order</DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="bg-slate-50 rounded-xl p-4">
              <div className="flex justify-between items-center">
                <span className="text-slate-600">Order Total</span>
                <span className="text-2xl font-bold text-purple-600">₹{cartTotal}</span>
              </div>
            </div>
            
            {upiSettings.enabled && (upiSettings.qrUrl || upiSettings.id) && (
              <div className="bg-purple-50 rounded-xl p-4 space-y-3">
                <p className="font-medium text-purple-900 text-center">Pay via UPI</p>
                {upiSettings.qrUrl && (
                  <img 
                    src={upiSettings.qrUrl.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${upiSettings.qrUrl}` : upiSettings.qrUrl}
                    alt="UPI QR Code"
                    className="w-48 h-48 mx-auto bg-white p-2 rounded-lg"
                  />
                )}
                {upiSettings.id && (
                  <p className="text-center text-sm text-purple-700">
                    UPI ID: <strong>{upiSettings.id}</strong>
                  </p>
                )}
                {upiSettings.number && (
                  <p className="text-center text-sm text-purple-700">
                    UPI Number: <strong>{upiSettings.number}</strong>
                  </p>
                )}
              </div>
            )}
          </div>
          
          <DialogFooter className="flex-col gap-2">
            <Button
              data-testid="place-order-btn"
              onClick={handlePlaceOrder}
              disabled={isOrdering}
              className="w-full h-12 bg-purple-600 hover:bg-purple-700"
            >
              {isOrdering ? 'Placing Order...' : 'Place Order'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Order Success Dialog */}
      <Dialog open={orderSuccess} onOpenChange={setOrderSuccess}>
        <DialogContent className="sm:max-w-md">
          <div className="text-center py-6">
            <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Check className="w-8 h-8 text-emerald-600" />
            </div>
            <h2 className="text-xl font-semibold text-slate-900 mb-2">Order Placed!</h2>
            <p className="text-slate-500 mb-4">
              Your order has been placed. {upiSettings.enabled ? 'Please complete payment.' : ''}
            </p>
            
            {upiSettings.enabled && currentOrder && (
              <div className="bg-purple-50 rounded-xl p-4 mb-4 space-y-2">
                <p className="font-medium text-purple-900">Amount: ₹{currentOrder.total}</p>
                {upiSettings.qrUrl && (
                  <img 
                    src={upiSettings.qrUrl.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${upiSettings.qrUrl}` : upiSettings.qrUrl}
                    alt="UPI QR Code"
                    className="w-40 h-40 mx-auto bg-white p-2 rounded-lg"
                  />
                )}
                {upiSettings.id && <p className="text-sm">UPI: {upiSettings.id}</p>}
              </div>
            )}
          </div>
          
          <DialogFooter className="flex-col gap-2">
            {upiSettings.enabled && (
              <Button
                onClick={markAsPaid}
                className="w-full bg-emerald-600 hover:bg-emerald-700"
              >
                I Have Paid
              </Button>
            )}
            <Button
              variant="outline"
              onClick={() => setOrderSuccess(false)}
              className="w-full"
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
