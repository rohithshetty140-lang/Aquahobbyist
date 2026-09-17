import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import BottomNav from '@/components/customer/BottomNav';
import { Package, ChevronRight, Clock, Check, Truck, Box, ArrowLeft, ShoppingBag, X, Phone } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { toast } from 'sonner';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const OrderHistoryPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [orders, setOrders] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState('all');
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);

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
      pending: { label: 'Requested', color: 'text-purple-600', bg: 'bg-purple-100', dot: 'bg-purple-500' },
      confirmed: { label: 'Confirmed', color: 'text-emerald-600', bg: 'bg-emerald-100', dot: 'bg-emerald-500' },
      processing: { label: 'Processing', color: 'text-blue-600', bg: 'bg-blue-100', dot: 'bg-blue-500' },
      packed: { label: 'Packed', color: 'text-blue-600', bg: 'bg-blue-100', dot: 'bg-blue-500' },
      shipped: { label: 'Shipped', color: 'text-sky-600', bg: 'bg-sky-100', dot: 'bg-sky-500' },
      out_for_delivery: { label: 'Out for Delivery', color: 'text-orange-600', bg: 'bg-orange-100', dot: 'bg-orange-500' },
      delivered: { label: 'Delivered', color: 'text-emerald-600', bg: 'bg-emerald-100', dot: 'bg-emerald-500' },
      cancelled: { label: 'Cancelled', color: 'text-red-600', bg: 'bg-red-100', dot: 'bg-red-500' },
      returned: { label: 'Returned', color: 'text-orange-600', bg: 'bg-orange-100', dot: 'bg-orange-500' },
      refunded: { label: 'Refunded', color: 'text-teal-600', bg: 'bg-teal-100', dot: 'bg-teal-500' },
    };
    return configs[status] || configs.pending;
  };

  const getTrackingSteps = () => [
    { id: 'requested', label: 'Requested' },
    { id: 'confirmed', label: 'Confirmed' },
    { id: 'processing', label: 'Processing' },
    { id: 'packed', label: 'Packed' },
    { id: 'out_for_delivery', label: 'Out for Delivery' },
    { id: 'delivered', label: 'Delivered' },
  ];

  const getCurrentStep = (status) => {
    const stepMap = {
      pending: 0,
      confirmed: 1,
      processing: 2,
      packed: 3,
      shipped: 4,
      out_for_delivery: 4,
      delivered: 5,
    };
    return stepMap[status] ?? 0;
  };

  const filteredOrders = orders.filter(order => {
    if (activeFilter === 'all') return true;
    if (activeFilter === 'active') return ['pending', 'confirmed', 'processing', 'packed', 'shipped', 'out_for_delivery'].includes(order.status);
    if (activeFilter === 'delivered') return order.status === 'delivered';
    if (activeFilter === 'cancelled') return ['cancelled', 'returned', 'refunded'].includes(order.status);
    return true;
  });

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    return new Date(dateStr).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatShortDate = (dateStr) => {
    if (!dateStr) return '';
    return new Date(dateStr).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });
  };

  const openOrderDetail = (order) => {
    setSelectedOrder(order);
    setDetailOpen(true);
  };

  const canCancelOrder = (status) => {
    return ['pending', 'confirmed'].includes(status);
  };

  const handleCancelOrder = async () => {
    if (!selectedOrder) return;
    try {
      await axios.patch(`${API}/orders/${selectedOrder.id}/cancel`, {}, { headers: getAuthHeaders() });
      toast.success('Order cancellation requested');
      fetchOrders();
      setDetailOpen(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to cancel order');
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] pb-24 max-w-md mx-auto">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-white border-b border-slate-100">
        <div className="px-4 py-3 flex items-center gap-3">
          <button
            onClick={() => navigate(-1)}
            data-testid="back-button"
            className="w-9 h-9 flex items-center justify-center text-slate-600 hover:bg-slate-100 rounded-lg"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <h1 className="text-lg font-bold text-slate-900">Order History</h1>
        </div>

        {/* Filters */}
        <div className="px-4 pb-3 flex gap-2 overflow-x-auto hide-scrollbar">
          {filters.map((filter) => (
            <button
              key={filter.id}
              onClick={() => setActiveFilter(filter.id)}
              data-testid={`filter-${filter.id}`}
              className={`px-3 py-1.5 rounded-full text-sm font-medium whitespace-nowrap transition-all ${
                activeFilter === filter.id
                  ? 'bg-purple-600 text-white'
                  : 'bg-white text-slate-600 border border-slate-200'
              }`}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </header>

      {/* Content */}
      <div className="p-4">
        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="animate-pulse bg-white rounded-2xl p-4 h-32"></div>
            ))}
          </div>
        ) : filteredOrders.length === 0 ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-white rounded-2xl p-8 shadow-sm border border-slate-100 text-center mt-4"
            data-testid="empty-orders"
          >
            <div className="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <ShoppingBag className="w-8 h-8 text-slate-300" />
            </div>
            <h3 className="text-base font-semibold text-slate-800 mb-2">No orders found</h3>
            <p className="text-sm text-slate-400 mb-5">
              {activeFilter === 'all' 
                ? "You haven't placed any orders yet."
                : `No ${activeFilter} orders found.`}
            </p>
            <Button
              onClick={() => navigate('/store')}
              className="bg-purple-600 hover:bg-purple-700 rounded-full"
            >
              Browse Products
            </Button>
          </motion.div>
        ) : (
          <div className="space-y-3">
            {filteredOrders.map((order, index) => {
              const statusConfig = getStatusConfig(order.status);
              const currentStep = getCurrentStep(order.status);
              const isActive = !['delivered', 'cancelled', 'returned', 'refunded'].includes(order.status);
              const isCancelled = ['cancelled', 'returned', 'refunded'].includes(order.status);

              return (
                <motion.div
                  key={order.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  onClick={() => openOrderDetail(order)}
                  data-testid={`order-card-${order.id}`}
                  className="bg-white rounded-2xl p-4 shadow-sm border border-slate-100 cursor-pointer active:scale-[0.99] transition-transform relative"
                >
                  {/* Order Header */}
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <p className="font-semibold text-slate-800 text-sm">
                        ORD-{order.id?.slice(0, 8).toUpperCase()}
                      </p>
                      <p className="text-xs text-slate-400">{formatShortDate(order.created_at)}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-base font-bold text-slate-800">₹{order.total}</p>
                      <p className="text-xs text-slate-400">{order.items?.length || 0} items</p>
                      <span className={`inline-block mt-1 px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase ${order.payment_status === 'paid' ? 'bg-emerald-100 text-emerald-700' : order.payment_status === 'failed' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-800'}`} data-testid={`order-payment-${order.id}`}>
                        {order.payment_status === 'cod' ? 'COD due' : order.payment_status || 'pending'}
                      </span>
                    </div>
                  </div>

                  {/* Tracking Progress (Compact) */}
                  {isActive && (
                    <div className="relative mb-2">
                      <div className="flex items-center gap-1">
                        {getTrackingSteps().slice(0, 5).map((step, i) => (
                          <div key={step.id} className="flex items-center flex-1">
                            <div 
                              className={`w-2 h-2 rounded-full ${
                                i <= currentStep ? 'bg-purple-600' : 'bg-slate-200'
                              }`}
                            />
                            {i < 4 && (
                              <div className={`flex-1 h-0.5 ${
                                i < currentStep ? 'bg-purple-600' : 'bg-slate-200'
                              }`} />
                            )}
                          </div>
                        ))}
                      </div>
                      <div className="flex justify-between mt-1">
                        <span className="text-[9px] text-slate-400">Requested</span>
                        <span className="text-[9px] text-slate-400">Delivered</span>
                      </div>
                    </div>
                  )}

                  {/* Status Badge */}
                  {isCancelled && (
                    <div className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${statusConfig.bg} ${statusConfig.color}`}>
                      <span className={`w-1.5 h-1.5 rounded-full ${statusConfig.dot}`}></span>
                      {statusConfig.label}
                    </div>
                  )}

                  <ChevronRight className="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-300" />
                </motion.div>
              );
            })}
          </div>
        )}
      </div>

      {/* Order Detail Dialog */}
      <Dialog open={detailOpen} onOpenChange={setDetailOpen}>
        <DialogContent className="sm:max-w-md max-h-[90vh] overflow-y-auto">
          {selectedOrder && (
            <>
              <DialogHeader>
                <div className="flex items-center justify-between">
                  <DialogTitle className="text-base">Order Details</DialogTitle>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusConfig(selectedOrder.status).bg} ${getStatusConfig(selectedOrder.status).color}`}>
                    {getStatusConfig(selectedOrder.status).label}
                  </span>
                </div>
                <DialogDescription>
                  ORD-{selectedOrder.id?.slice(0, 8).toUpperCase()} • {formatDate(selectedOrder.created_at)}
                </DialogDescription>
                <p className="text-xs text-slate-500" data-testid="detail-payment-status">
                  Payment: <span className="font-semibold uppercase">{selectedOrder.payment_status === 'cod' ? 'COD due' : selectedOrder.payment_status || 'pending'}</span>
                  {selectedOrder.payment_method ? ` • ${selectedOrder.payment_method.toUpperCase()}` : ''}
                </p>
              </DialogHeader>

              <div className="space-y-4 py-4">
                {/* Order Items */}
                <div>
                  <h4 className="text-sm font-semibold text-slate-700 mb-2">
                    Order Items ({selectedOrder.items?.length || 0})
                  </h4>
                  <div className="space-y-2">
                    {selectedOrder.items?.map((item, i) => (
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
                  </div>
                </div>

                {/* Order Summary */}
                <div className="bg-slate-50 rounded-xl p-3 space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-500">Subtotal</span>
                    <span className="font-medium">₹{selectedOrder.total}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-500">Shipping</span>
                    <span className="text-emerald-600 font-medium">FREE</span>
                  </div>
                  <div className="flex justify-between pt-2 border-t border-slate-200">
                    <span className="font-semibold">Total</span>
                    <span className="font-bold text-purple-600">₹{selectedOrder.total}</span>
                  </div>
                </div>

                {/* Tracking (for active orders) */}
                {!['delivered', 'cancelled', 'returned', 'refunded'].includes(selectedOrder.status) && (
                  <div>
                    <h4 className="text-sm font-semibold text-slate-700 mb-3">Tracking</h4>
                    <div className="relative pl-4">
                      {getTrackingSteps().map((step, i) => {
                        const current = getCurrentStep(selectedOrder.status);
                        const isCompleted = i <= current;
                        const isCurrent = i === current;
                        return (
                          <div key={step.id} className="relative pb-4 last:pb-0">
                            <div className={`absolute left-0 w-2 h-2 rounded-full -translate-x-1/2 ${
                              isCompleted ? 'bg-purple-600' : 'bg-slate-200'
                            }`} />
                            {i < getTrackingSteps().length - 1 && (
                              <div className={`absolute left-0 w-0.5 h-full top-2 -translate-x-1/2 ${
                                i < current ? 'bg-purple-600' : 'bg-slate-200'
                              }`} />
                            )}
                            <span className={`text-xs ml-3 ${
                              isCurrent ? 'font-semibold text-purple-600' : isCompleted ? 'text-slate-700' : 'text-slate-400'
                            }`}>
                              {step.label}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              <DialogFooter className="flex-col gap-2">
                {canCancelOrder(selectedOrder.status) && (
                  <Button
                    variant="outline"
                    onClick={handleCancelOrder}
                    className="w-full border-red-200 text-red-600 hover:bg-red-50"
                  >
                    Request Cancellation
                  </Button>
                )}
                <Button
                  variant="outline"
                  onClick={() => toast.info('Contact shop feature coming soon!')}
                  className="w-full"
                >
                  <Phone className="w-4 h-4 mr-2" />
                  Contact Shop
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>

      <BottomNav />
    </div>
  );
};

export default OrderHistoryPage;
