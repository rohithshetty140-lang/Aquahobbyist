import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Package, ChevronRight, ShoppingBag, Check, Truck, Clock, Box } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const RecentOrders = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [orders, setOrders] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchOrders();
  }, []);

  const fetchOrders = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/orders`, { headers: getAuthHeaders() });
      // Get the 2 most recent orders
      const recentOrders = (response.data || []).slice(0, 2);
      setOrders(recentOrders);
    } catch (error) {
      console.error('Error fetching orders:', error);
    }
    setIsLoading(false);
  };

  const getStatusConfig = (status) => {
    const configs = {
      pending: { label: 'Processing', icon: Clock, color: 'text-amber-600', bg: 'bg-amber-100' },
      confirmed: { label: 'Confirmed', icon: Check, color: 'text-emerald-600', bg: 'bg-emerald-100' },
      shipped: { label: 'Shipped', icon: Truck, color: 'text-sky-600', bg: 'bg-sky-100' },
      out_for_delivery: { label: 'Out for Delivery', icon: Truck, color: 'text-purple-600', bg: 'bg-purple-100' },
      delivered: { label: 'Delivered', icon: Check, color: 'text-slate-600', bg: 'bg-slate-100' },
      cancelled: { label: 'Cancelled', icon: Box, color: 'text-red-600', bg: 'bg-red-100' },
    };
    return configs[status] || configs.pending;
  };

  const getTrackingSteps = (status) => {
    const steps = ['Confirmed', 'Processing', 'Shipped', 'Delivered'];
    const statusIndex = {
      pending: 1,
      confirmed: 1,
      shipped: 2,
      out_for_delivery: 2,
      delivered: 3,
    };
    return { steps, current: statusIndex[status] || 0 };
  };

  if (isLoading) {
    return (
      <section className="px-6 py-4">
        <div className="animate-pulse space-y-4">
          <div className="h-6 w-32 bg-slate-200 rounded"></div>
          <div className="h-32 bg-slate-100 rounded-3xl"></div>
        </div>
      </section>
    );
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="px-6 py-4"
      data-testid="recent-orders-section"
    >
      {/* Section Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-lg font-bold text-slate-800 tracking-tight">Recent Orders</h2>
          <p className="text-xs text-slate-400">Track your product orders</p>
        </div>
        {orders.length > 0 && (
          <button
            onClick={() => navigate('/orders')}
            data-testid="view-all-orders"
            className="flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-slate-700"
          >
            View All
            <ChevronRight className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Orders List */}
      {orders.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-white rounded-3xl p-8 shadow-[0_8px_30px_rgba(0,0,0,0.03)] border border-slate-100 text-center"
          data-testid="empty-orders"
        >
          <div className="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <ShoppingBag className="w-8 h-8 text-slate-300" />
          </div>
          <h3 className="text-base font-semibold text-slate-700 mb-1">No product orders yet</h3>
          <p className="text-sm text-slate-400 mb-5">
            Browse our collection of aquarium supplies and fish care products.
          </p>
          <button
            onClick={() => navigate('/store')}
            data-testid="shop-products-cta"
            className="bg-slate-900 text-white px-6 py-3 rounded-full text-sm font-semibold hover:bg-slate-800 transition-colors active:scale-95"
          >
            Shop Products
          </button>
        </motion.div>
      ) : (
        <div className="space-y-4">
          {orders.map((order, index) => {
            const statusConfig = getStatusConfig(order.status);
            const { steps, current } = getTrackingSteps(order.status);
            const StatusIcon = statusConfig.icon;
            
            // Get first item name
            const firstItem = order.items?.[0]?.name || 'Product Order';
            const itemCount = order.items?.length || 0;
            
            return (
              <motion.div
                key={order.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 * index }}
                onClick={() => navigate('/orders')}
                data-testid={`order-card-${order.id}`}
                className="bg-white rounded-3xl p-5 shadow-[0_8px_30px_rgba(0,0,0,0.03)] border border-slate-100 cursor-pointer active:scale-[0.98] transition-transform"
              >
                {/* Order Header */}
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div className={`w-10 h-10 ${statusConfig.bg} rounded-xl flex items-center justify-center`}>
                      <StatusIcon className={`w-5 h-5 ${statusConfig.color}`} />
                    </div>
                    <div>
                      <h3 className="font-semibold text-slate-800 text-sm">
                        {firstItem}
                        {itemCount > 1 && <span className="text-slate-400"> +{itemCount - 1} more</span>}
                      </h3>
                      <p className="text-xs text-slate-400">{statusConfig.label}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-slate-800">₹{order.total}</p>
                  </div>
                </div>

                {/* Tracking Progress */}
                {order.status !== 'delivered' && order.status !== 'cancelled' && (
                  <div className="relative">
                    <div className="flex justify-between items-center">
                      {steps.map((step, i) => (
                        <div key={step} className="flex flex-col items-center flex-1">
                          <div 
                            className={`w-3 h-3 rounded-full ${
                              i <= current ? 'bg-slate-800' : 'bg-slate-200'
                            } z-10 relative`}
                          />
                          <span className={`text-[9px] mt-1 ${
                            i <= current ? 'text-slate-700 font-medium' : 'text-slate-400'
                          }`}>
                            {step}
                          </span>
                        </div>
                      ))}
                    </div>
                    {/* Progress Line */}
                    <div className="absolute top-1.5 left-0 right-0 h-0.5 bg-slate-200 -z-0">
                      <div 
                        className="h-full bg-slate-800 transition-all duration-500"
                        style={{ width: `${(current / (steps.length - 1)) * 100}%` }}
                      />
                    </div>
                  </div>
                )}
              </motion.div>
            );
          })}
        </div>
      )}
    </motion.section>
  );
};

export default RecentOrders;
