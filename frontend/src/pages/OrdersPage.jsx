import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import BottomNav from '@/components/customer/BottomNav';
import { Package, ChevronRight, Clock, Check, Truck, Box, ArrowLeft, ShoppingBag, Search, Filter } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const OrdersPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [orders, setOrders] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState('all');

  const filters = [
    { id: 'all', label: 'All' },
    { id: 'active', label: 'Active' },
    { id: 'delivered', label: 'Delivered' },
    { id: 'cancelled', label: 'Cancelled' },
  ];

  useEffect(() => {
    fetchOrders();
  }, []);

  const fetchOrders = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/orders`, { headers: getAuthHeaders() });
      setOrders(response.data || []);
    } catch (error) {
      console.error('Error fetching orders:', error);
    }
    setIsLoading(false);
  };

  const getStatusConfig = (status) => {
    const configs = {
      pending: { label: 'Processing', icon: Clock, color: 'text-amber-600', bg: 'bg-amber-100', dot: 'bg-amber-500' },
      confirmed: { label: 'Confirmed', icon: Check, color: 'text-emerald-600', bg: 'bg-emerald-100', dot: 'bg-emerald-500' },
      shipped: { label: 'Shipped', icon: Truck, color: 'text-sky-600', bg: 'bg-sky-100', dot: 'bg-sky-500' },
      out_for_delivery: { label: 'Out for Delivery', icon: Truck, color: 'text-purple-600', bg: 'bg-purple-100', dot: 'bg-purple-500' },
      delivered: { label: 'Delivered', icon: Check, color: 'text-slate-600', bg: 'bg-slate-100', dot: 'bg-slate-400' },
      cancelled: { label: 'Cancelled', icon: Box, color: 'text-red-600', bg: 'bg-red-100', dot: 'bg-red-500' },
      returned: { label: 'Returned', icon: Box, color: 'text-orange-600', bg: 'bg-orange-100', dot: 'bg-orange-500' },
      refunded: { label: 'Refunded', icon: Check, color: 'text-teal-600', bg: 'bg-teal-100', dot: 'bg-teal-500' },
    };
    return configs[status] || configs.pending;
  };

  const getTrackingSteps = (status) => {
    const steps = [
      { id: 'confirmed', label: 'Confirmed' },
      { id: 'processing', label: 'Processing' },
      { id: 'shipped', label: 'Shipped' },
      { id: 'delivered', label: 'Delivered' },
    ];
    const statusIndex = {
      pending: 0,
      confirmed: 0,
      shipped: 2,
      out_for_delivery: 2,
      delivered: 3,
    };
    return { steps, current: statusIndex[status] || 0 };
  };

  const filteredOrders = orders.filter(order => {
    if (activeFilter === 'all') return true;
    if (activeFilter === 'active') return ['pending', 'confirmed', 'shipped', 'out_for_delivery'].includes(order.status);
    if (activeFilter === 'delivered') return order.status === 'delivered';
    if (activeFilter === 'cancelled') return ['cancelled', 'returned', 'refunded'].includes(order.status);
    return true;
  });

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    return new Date(dateStr).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] pb-32 max-w-md mx-auto">
      {/* Header */}
      <motion.header
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="sticky top-0 z-50 bg-[#F8FAFC]/90 backdrop-blur-xl border-b border-slate-100/50"
      >
        <div className="px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate('/customer')}
            data-testid="orders-back-button"
            className="w-10 h-10 flex items-center justify-center text-slate-600 hover:text-slate-800 rounded-xl hover:bg-slate-100 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div className="flex-1">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">My Orders</h1>
            <p className="text-xs text-slate-400">Track your product orders</p>
          </div>
        </div>

        {/* Filters */}
        <div className="px-6 pb-3 flex gap-2 overflow-x-auto hide-scrollbar">
          {filters.map((filter) => (
            <button
              key={filter.id}
              onClick={() => setActiveFilter(filter.id)}
              data-testid={`filter-${filter.id}`}
              className={`px-4 py-2 rounded-full text-sm font-semibold whitespace-nowrap transition-all ${
                activeFilter === filter.id
                  ? 'bg-slate-900 text-white'
                  : 'bg-white text-slate-600 border border-slate-200 hover:border-slate-300'
              }`}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </motion.header>

      {/* Content */}
      <div className="px-6 py-6">
        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="animate-pulse bg-white rounded-3xl p-5 h-40"></div>
            ))}
          </div>
        ) : filteredOrders.length === 0 ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-white rounded-3xl p-8 shadow-[0_8px_30px_rgba(0,0,0,0.03)] border border-slate-100 text-center mt-8"
            data-testid="empty-orders-state"
          >
            <div className="w-20 h-20 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-5">
              <ShoppingBag className="w-10 h-10 text-slate-300" />
            </div>
            <h3 className="text-lg font-bold text-slate-800 mb-2">No orders found</h3>
            <p className="text-sm text-slate-400 mb-6">
              {activeFilter === 'all' 
                ? "You haven't placed any orders yet. Explore our products!"
                : `No ${activeFilter} orders found.`}
            </p>
            <button
              onClick={() => navigate('/store')}
              data-testid="browse-products-cta"
              className="bg-slate-900 text-white px-6 py-3 rounded-full text-sm font-semibold hover:bg-slate-800 transition-colors active:scale-95"
            >
              Browse Products
            </button>
          </motion.div>
        ) : (
          <AnimatePresence mode="popLayout">
            <div className="space-y-4">
              {filteredOrders.map((order, index) => {
                const statusConfig = getStatusConfig(order.status);
                const { steps, current } = getTrackingSteps(order.status);
                const StatusIcon = statusConfig.icon;
                const isActive = !['delivered', 'cancelled', 'returned', 'refunded'].includes(order.status);

                return (
                  <motion.div
                    key={order.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -20 }}
                    transition={{ delay: index * 0.05 }}
                    data-testid={`order-card-${order.id}`}
                    className="bg-white rounded-3xl p-5 shadow-[0_8px_30px_rgba(0,0,0,0.03)] border border-slate-100"
                  >
                    {/* Order Header */}
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-center gap-3">
                        <div className={`w-11 h-11 ${statusConfig.bg} rounded-xl flex items-center justify-center`}>
                          <StatusIcon className={`w-5 h-5 ${statusConfig.color}`} />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <span className={`w-2 h-2 rounded-full ${statusConfig.dot}`}></span>
                            <span className={`text-sm font-semibold ${statusConfig.color}`}>{statusConfig.label}</span>
                          </div>
                          <p className="text-xs text-slate-400 mt-0.5">{formatDate(order.created_at)}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-lg font-bold text-slate-800">₹{order.total}</p>
                        <p className="text-xs text-slate-400">{order.items?.length || 0} items</p>
                      </div>
                    </div>

                    {/* Items Preview */}
                    <div className="mb-4 space-y-2">
                      {order.items?.slice(0, 2).map((item, i) => (
                        <div key={i} className="flex items-center justify-between py-2 border-b border-slate-50 last:border-0">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 bg-slate-100 rounded-lg flex items-center justify-center">
                              <Package className="w-5 h-5 text-slate-400" />
                            </div>
                            <div>
                              <p className="text-sm font-medium text-slate-700">{item.name}</p>
                              <p className="text-xs text-slate-400">Qty: {item.quantity}</p>
                            </div>
                          </div>
                          <p className="text-sm font-semibold text-slate-700">₹{item.subtotal || item.price * item.quantity}</p>
                        </div>
                      ))}
                      {order.items?.length > 2 && (
                        <p className="text-xs text-slate-400 text-center pt-1">+{order.items.length - 2} more items</p>
                      )}
                    </div>

                    {/* Tracking Progress (only for active orders) */}
                    {isActive && (
                      <div className="relative mt-4 pt-4 border-t border-slate-100">
                        <p className="text-xs font-semibold text-slate-500 mb-3">Tracking</p>
                        <div className="flex justify-between items-center relative">
                          {steps.map((step, i) => (
                            <div key={step.id} className="flex flex-col items-center flex-1 z-10">
                              <div 
                                className={`w-4 h-4 rounded-full border-2 ${
                                  i <= current 
                                    ? 'bg-slate-800 border-slate-800' 
                                    : 'bg-white border-slate-200'
                                }`}
                              />
                              <span className={`text-[9px] mt-1.5 text-center ${
                                i <= current ? 'text-slate-700 font-semibold' : 'text-slate-400'
                              }`}>
                                {step.label}
                              </span>
                            </div>
                          ))}
                          {/* Progress Line */}
                          <div className="absolute top-2 left-4 right-4 h-0.5 bg-slate-200 -z-0">
                            <div 
                              className="h-full bg-slate-800 transition-all duration-500"
                              style={{ width: `${(current / (steps.length - 1)) * 100}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    )}
                  </motion.div>
                );
              })}
            </div>
          </AnimatePresence>
        )}
      </div>

      {/* Bottom Navigation */}
      <BottomNav />
    </div>
  );
};

export default OrdersPage;
