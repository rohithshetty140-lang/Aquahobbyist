import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Calendar } from '@/components/ui/calendar';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
  DropdownMenuLabel
} from '@/components/ui/dropdown-menu';
import { toast } from 'sonner';
import { format } from 'date-fns';
import { 
  ArrowLeft, 
  Calendar as CalendarIcon, 
  Star, 
  Users,
  Check,
  X,
  Clock,
  RefreshCw,
  CheckCircle,
  XCircle,
  IndianRupee,
  Download,
  Settings,
  Package,
  ShoppingCart,
  Camera,
  Store,
  UserPlus,
  ChevronDown,
  Briefcase,
  LayoutGrid,
  Wrench,
  Image as ImageIcon,
  Shield
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const WS_URL = process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://');

const AdminDashboard = () => {
  const { getAuthHeaders, isSuperAdmin } = useAuth();
  const navigate = useNavigate();
  const wsRef = useRef(null);
  const [activeTab, setActiveTab] = useState('bookings');
  const [stats, setStats] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [productOrders, setProductOrders] = useState([]);
  const [customerActivity, setCustomerActivity] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  
  // Reschedule dialog
  const [rescheduleDialog, setRescheduleDialog] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [rescheduleDate, setRescheduleDate] = useState(null);
  const [rescheduleTime, setRescheduleTime] = useState('');
  const [availableSlots, setAvailableSlots] = useState([]);
  const [isExporting, setIsExporting] = useState(false);

  useEffect(() => {
    fetchData();
    
    // Set up WebSocket connection for real-time updates
    const connectWebSocket = () => {
      if (WS_URL) {
        try {
          wsRef.current = new WebSocket(`${WS_URL}/ws/bookings`);
          
          wsRef.current.onopen = () => {
            console.log('Admin WebSocket connected');
          };
          
          wsRef.current.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'booking_update') {
              fetchData(true);
            }
          };
          
          wsRef.current.onclose = () => {
            console.log('Admin WebSocket disconnected, reconnecting...');
            setTimeout(connectWebSocket, 5000);
          };
          
          wsRef.current.onerror = () => {};
        } catch (e) {
          console.error('Admin WebSocket connection error:', e);
        }
      }
    };
    
    connectWebSocket();
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  const handleManualRefresh = async () => {
    setIsRefreshing(true);
    await fetchData();
    setIsRefreshing(false);
    toast.success('Data refreshed!');
  };

  const fetchData = async (silent = false) => {
    if (!silent) setIsLoading(true);
    try {
      const [statsRes, bookingsRes, reviewsRes, ordersRes, activityRes] = await Promise.all([
        axios.get(`${API}/admin/stats`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/bookings`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/reviews`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/orders`, { headers: getAuthHeaders() }).catch(() => ({ data: [] })),
        axios.get(`${API}/admin/customer-activity`, { headers: getAuthHeaders() }).catch(() => ({ data: [] }))
      ]);
      setStats(statsRes.data);
      setBookings(bookingsRes.data);
      setReviews(reviewsRes.data);
      setProductOrders(ordersRes.data);
      setCustomerActivity(activityRes.data);
    } catch (error) {
      console.error('Error fetching admin data:', error);
      if (!silent) toast.error('Failed to load admin data');
    }
    if (!silent) setIsLoading(false);
  };

  const updateBookingStatus = async (bookingId, status, rescheduleData = null) => {
    try {
      const data = { status };
      if (rescheduleData) {
        data.reschedule_date = rescheduleData.date;
        data.reschedule_time = rescheduleData.time;
      }
      await axios.patch(`${API}/admin/bookings/${bookingId}`, data, {
        headers: getAuthHeaders()
      });
      toast.success(`Booking ${status}`);
      fetchData();
      setRescheduleDialog(false);
    } catch (error) {
      console.error('Error updating booking:', error);
      toast.error('Failed to update booking');
    }
  };

  const updateReviewStatus = async (reviewId, status) => {
    try {
      await axios.patch(`${API}/admin/reviews/${reviewId}?status=${status}`, {}, {
        headers: getAuthHeaders()
      });
      toast.success(`Review ${status}`);
      fetchData();
    } catch (error) {
      console.error('Error updating review:', error);
      toast.error('Failed to update review');
    }
  };

  const fetchAvailability = async (date) => {
    try {
      const response = await axios.get(`${API}/availability?date=${format(date, 'yyyy-MM-dd')}`, {
        headers: getAuthHeaders()
      });
      setAvailableSlots(response.data.available_slots);
    } catch (error) {
      setAvailableSlots([]);
    }
  };

  const openRescheduleDialog = (booking) => {
    setSelectedBooking(booking);
    setRescheduleDate(null);
    setRescheduleTime('');
    setAvailableSlots([]);
    setRescheduleDialog(true);
  };

  const handleReschedule = () => {
    if (!rescheduleDate || !rescheduleTime) {
      toast.error('Please select date and time');
      return;
    }
    updateBookingStatus(selectedBooking.id, 'rescheduled', {
      date: format(rescheduleDate, 'yyyy-MM-dd'),
      time: rescheduleTime
    });
  };

  const handleExportBookings = async () => {
    setIsExporting(true);
    try {
      const response = await axios.get(`${API}/admin/export/bookings`, {
        headers: getAuthHeaders(),
        responseType: 'blob'
      });
      
      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `aquaworld_bookings_${new Date().toISOString().slice(0,10)}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
      toast.success('Bookings exported successfully!');
    } catch (error) {
      console.error('Export error:', error);
      toast.error('Failed to export bookings');
    }
    setIsExporting(false);
  };

  const updateOrderStatus = async (orderId, status) => {
    try {
      await axios.patch(`${API}/admin/orders/${orderId}/status?status=${status}`, {}, {
        headers: getAuthHeaders()
      });
      toast.success(`Order ${status}`);
      fetchData();
    } catch (error) {
      console.error('Error updating order:', error);
      toast.error('Failed to update order');
    }
  };

  const verifyPayment = async (orderId, verified) => {
    try {
      await axios.patch(`${API}/admin/orders/${orderId}/verify-payment?verified=${verified}`, {}, {
        headers: getAuthHeaders()
      });
      toast.success(verified ? 'Payment verified!' : 'Payment rejected');
      fetchData();
    } catch (error) {
      console.error('Error verifying payment:', error);
      toast.error('Failed to verify payment');
    }
  };

  const getStatusBadge = (status) => {
    const styles = {
      requested: 'bg-amber-100 text-amber-700',
      confirmed: 'bg-emerald-100 text-emerald-700',
      completed: 'bg-sky-100 text-sky-700',
      cancelled: 'bg-red-100 text-red-700',
      rescheduled: 'bg-purple-100 text-purple-700',
      pending: 'bg-amber-100 text-amber-700',
      approved: 'bg-emerald-100 text-emerald-700',
      rejected: 'bg-red-100 text-red-700'
    };
    return (
      <Badge className={`${styles[status] || 'bg-slate-100 text-slate-700'} capitalize`}>
        {status}
      </Badge>
    );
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
        <div className="max-w-4xl mx-auto px-4 py-3">
          <div className="flex items-center gap-3 mb-3">
            <Button
              variant="ghost"
              size="icon"
              data-testid="back-btn"
              onClick={() => navigate('/')}
              className="text-slate-600 shrink-0"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <h1 className="font-heading text-lg font-bold text-slate-900 flex-1 truncate">Admin Dashboard</h1>
            <Button
              data-testid="refresh-btn"
              onClick={handleManualRefresh}
              disabled={isRefreshing}
              variant="outline"
              size="sm"
              className="rounded-full shrink-0"
            >
              <RefreshCw className={`w-4 h-4 ${isRefreshing ? 'animate-spin' : ''}`} />
            </Button>
          </div>
          <div className="flex gap-2 overflow-x-auto pb-1 -mx-1 px-1 scrollbar-hide">
            <Button
              data-testid="export-btn"
              onClick={handleExportBookings}
              disabled={isExporting}
              size="sm"
              className="rounded-full bg-emerald-600 hover:bg-emerald-700 text-white shrink-0 text-xs"
            >
              <Download className="w-3.5 h-3.5 mr-1" /> Export
            </Button>
            
            {/* Management Dropdown */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" className="rounded-full text-xs gap-1" data-testid="management-dropdown">
                  <Briefcase className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Management</span>
                  <ChevronDown className="w-3 h-3 opacity-50" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="w-44">
                <DropdownMenuLabel className="text-xs text-slate-500">Operations</DropdownMenuLabel>
                <DropdownMenuItem onClick={() => navigate('/admin/products')} data-testid="products-menu-item">
                  <Package className="w-4 h-4 mr-2" /> Products
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => navigate('/admin/amc')} data-testid="amc-menu-item">
                  <Star className="w-4 h-4 mr-2" /> AMC Plans
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuLabel className="text-xs text-slate-500">Staff</DropdownMenuLabel>
                <DropdownMenuItem onClick={() => navigate('/admin/staff-requests')} data-testid="staff-requests-menu-item">
                  <UserPlus className="w-4 h-4 mr-2" /> Staff Requests
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => navigate('/admin/users')} data-testid="users-menu-item">
                  <Users className="w-4 h-4 mr-2" /> All Users
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            {/* Business Dropdown */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" className="rounded-full text-xs gap-1" data-testid="business-dropdown">
                  <LayoutGrid className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Business</span>
                  <ChevronDown className="w-3 h-3 opacity-50" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="w-44">
                <DropdownMenuLabel className="text-xs text-slate-500">Pricing & Slots</DropdownMenuLabel>
                <DropdownMenuItem onClick={() => navigate('/admin/pricing')} data-testid="pricing-menu-item">
                  <IndianRupee className="w-4 h-4 mr-2" /> Pricing
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => navigate('/admin/slots')} data-testid="slots-menu-item">
                  <Clock className="w-4 h-4 mr-2" /> Slots
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuLabel className="text-xs text-slate-500">Content</DropdownMenuLabel>
                <DropdownMenuItem onClick={() => navigate('/admin/gallery')} data-testid="gallery-menu-item">
                  <ImageIcon className="w-4 h-4 mr-2" /> Gallery
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            {/* Settings Dropdown */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" className="rounded-full text-xs gap-1" data-testid="settings-dropdown">
                  <Settings className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Settings</span>
                  <ChevronDown className="w-3 h-3 opacity-50" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                <DropdownMenuItem onClick={() => navigate('/admin/settings')} data-testid="settings-menu-item">
                  <Wrench className="w-4 h-4 mr-2" /> Shop Settings
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => navigate('/admin/business-config')} data-testid="business-config-menu-item">
                  <Settings className="w-4 h-4 mr-2" /> Business Config
                </DropdownMenuItem>
                {isSuperAdmin() && (
                  <>
                    <DropdownMenuSeparator />
                    <DropdownMenuLabel className="text-xs text-purple-600">Super Admin</DropdownMenuLabel>
                    <DropdownMenuItem onClick={() => navigate('/admin/shop-requests')} data-testid="shop-requests-menu-item" className="text-purple-700">
                      <Store className="w-4 h-4 mr-2" /> Shop Registrations
                    </DropdownMenuItem>
                  </>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-4 border border-slate-200"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-sky-100 rounded-lg flex items-center justify-center">
                  <CalendarIcon className="w-5 h-5 text-sky-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.bookings.total}</p>
                  <p className="text-xs text-slate-500">Total Bookings</p>
                </div>
              </div>
            </motion.div>
            
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white rounded-xl p-4 border border-slate-200"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-amber-100 rounded-lg flex items-center justify-center">
                  <Clock className="w-5 h-5 text-amber-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.bookings.pending}</p>
                  <p className="text-xs text-slate-500">Pending</p>
                </div>
              </div>
            </motion.div>
            
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-white rounded-xl p-4 border border-slate-200"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-amber-100 rounded-lg flex items-center justify-center">
                  <Star className="w-5 h-5 text-amber-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.reviews.pending}</p>
                  <p className="text-xs text-slate-500">Reviews Pending</p>
                </div>
              </div>
            </motion.div>
            
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="bg-white rounded-xl p-4 border border-slate-200"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-emerald-100 rounded-lg flex items-center justify-center">
                  <Users className="w-5 h-5 text-emerald-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.users}</p>
                  <p className="text-xs text-slate-500">Users</p>
                </div>
              </div>
            </motion.div>
          </div>
        )}

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-4 mb-6">
            <TabsTrigger value="bookings" data-testid="tab-bookings">
              Bookings
            </TabsTrigger>
            <TabsTrigger value="orders" data-testid="tab-orders">
              Orders
            </TabsTrigger>
            <TabsTrigger value="customers" data-testid="tab-customers">
              Customers
            </TabsTrigger>
            <TabsTrigger value="reviews" data-testid="tab-reviews">
              Reviews
            </TabsTrigger>
          </TabsList>

          <TabsContent value="bookings" className="space-y-4">
            {bookings.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                No bookings yet
              </div>
            ) : (
              bookings.map((booking) => (
                <motion.div
                  key={booking.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`booking-item-${booking.id}`}
                  className="bg-white rounded-xl p-4 border border-slate-200"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <h3 className="font-semibold text-slate-900">{booking.user_name}</h3>
                        {getStatusBadge(booking.status)}
                      </div>
                      <p className="text-sm text-slate-500">{booking.user_phone}</p>
                      {booking.service_address && (
                        <p className="text-sm text-slate-600 bg-slate-50 px-2 py-1 rounded mt-1">
                          📍 {booking.service_address}
                        </p>
                      )}
                    </div>
                    <div className="text-right">
                      <p className="font-medium text-slate-900 capitalize">
                        {booking.service_type} ({booking.tank_size})
                      </p>
                      <p className="text-sm text-sky-600">{booking.price_range}</p>
                    </div>
                  </div>
                  
                  <div className="mt-3 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-4">
                    <div className="text-sm text-slate-600">
                      <span className="font-medium">{booking.date}</span> at {booking.time_slot}
                    </div>
                    
                    {['requested', 'rescheduled'].includes(booking.status) && (
                      <div className="flex gap-2 flex-wrap">
                        <Button
                          size="sm"
                          data-testid={`confirm-booking-${booking.id}-btn`}
                          onClick={() => updateBookingStatus(booking.id, 'confirmed')}
                          className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full"
                        >
                          <Check className="w-4 h-4 mr-1" /> Confirm
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          data-testid={`reschedule-booking-${booking.id}-btn`}
                          onClick={() => openRescheduleDialog(booking)}
                          className="rounded-full"
                        >
                          <RefreshCw className="w-4 h-4 mr-1" /> Reschedule
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          data-testid={`cancel-booking-${booking.id}-btn`}
                          onClick={() => updateBookingStatus(booking.id, 'cancelled')}
                          className="rounded-full"
                        >
                          <X className="w-4 h-4 mr-1" /> Cancel
                        </Button>
                      </div>
                    )}
                    
                    {booking.status === 'confirmed' && (
                      <Button
                        size="sm"
                        data-testid={`complete-booking-${booking.id}-btn`}
                        onClick={() => updateBookingStatus(booking.id, 'completed')}
                        className="bg-sky-600 hover:bg-sky-700 text-white rounded-full"
                      >
                        <CheckCircle className="w-4 h-4 mr-1" /> Mark Complete
                      </Button>
                    )}
                  </div>
                  
                  {booking.notes && (
                    <p className="mt-2 text-sm text-slate-500 italic">Note: {booking.notes}</p>
                  )}
                </motion.div>
              ))
            )}
          </TabsContent>

          {/* Product Orders Tab */}
          <TabsContent value="orders" className="space-y-4">
            {productOrders.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                No product orders yet
              </div>
            ) : (
              productOrders.map((order) => (
                <motion.div
                  key={order.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`order-item-${order.id}`}
                  className="bg-white rounded-xl p-4 border border-slate-200"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <h3 className="font-semibold text-slate-900">{order.user_name}</h3>
                        {getStatusBadge(order.status)}
                        {order.payment_status && (
                          <Badge className={`capitalize ${
                            order.payment_status === 'paid' ? 'bg-emerald-100 text-emerald-700' :
                            order.payment_status === 'pending_verification' ? 'bg-amber-100 text-amber-700' :
                            'bg-slate-100 text-slate-700'
                          }`}>
                            {order.payment_status === 'pending_verification' ? 'Payment Pending' : order.payment_status}
                          </Badge>
                        )}
                      </div>
                      <p className="text-sm text-slate-500">{order.user_phone}</p>
                      {order.delivery_address && (
                        <p className="text-xs text-slate-500">Deliver to: {order.delivery_address}</p>
                      )}
                    </div>
                    <div className="text-right">
                      <p className="text-xl font-bold text-purple-600">₹{order.total}</p>
                      <p className="text-xs text-slate-400">
                        {new Date(order.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  
                  <div className="mt-3 space-y-1 bg-slate-50 rounded-lg p-3">
                    {order.items?.map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between text-sm">
                        <span className="text-slate-700">{item.name} x{item.quantity}</span>
                        <span className="text-slate-600">₹{item.subtotal}</span>
                      </div>
                    ))}
                  </div>
                  
                  {order.notes && (
                    <p className="mt-2 text-sm text-slate-500 italic">Note: {order.notes}</p>
                  )}
                  
                  <div className="mt-3 pt-3 border-t border-slate-100 flex flex-wrap gap-2">
                    {order.payment_status === 'pending_verification' && (
                      <>
                        <Button
                          size="sm"
                          data-testid={`verify-payment-${order.id}-btn`}
                          onClick={() => verifyPayment(order.id, true)}
                          className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full"
                        >
                          <Check className="w-4 h-4 mr-1" /> Verify Payment
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          data-testid={`reject-payment-${order.id}-btn`}
                          onClick={() => verifyPayment(order.id, false)}
                          className="rounded-full text-red-600"
                        >
                          <X className="w-4 h-4 mr-1" /> Reject
                        </Button>
                      </>
                    )}
                    {order.status === 'pending' && order.payment_status !== 'pending_verification' && (
                      <Button
                        size="sm"
                        data-testid={`confirm-order-${order.id}-btn`}
                        onClick={() => updateOrderStatus(order.id, 'confirmed')}
                        className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full"
                      >
                        <Check className="w-4 h-4 mr-1" /> Confirm
                      </Button>
                    )}
                    {order.status === 'confirmed' && (
                      <Button
                        size="sm"
                        data-testid={`ship-order-${order.id}-btn`}
                        onClick={() => updateOrderStatus(order.id, 'shipped')}
                        className="bg-sky-600 hover:bg-sky-700 text-white rounded-full"
                      >
                        <Package className="w-4 h-4 mr-1" /> Mark Shipped
                      </Button>
                    )}
                    {order.status === 'shipped' && (
                      <Button
                        size="sm"
                        data-testid={`deliver-order-${order.id}-btn`}
                        onClick={() => updateOrderStatus(order.id, 'delivered')}
                        className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full"
                      >
                        <CheckCircle className="w-4 h-4 mr-1" /> Delivered
                      </Button>
                    )}
                    {['pending', 'confirmed'].includes(order.status) && (
                      <Button
                        size="sm"
                        variant="destructive"
                        data-testid={`cancel-order-${order.id}-btn`}
                        onClick={() => updateOrderStatus(order.id, 'cancelled')}
                        className="rounded-full"
                      >
                        <X className="w-4 h-4 mr-1" /> Cancel
                      </Button>
                    )}
                  </div>
                </motion.div>
              ))
            )}
          </TabsContent>

          {/* Customers Tab - Bookings + Orders grouped by customer */}
          <TabsContent value="customers" className="space-y-4">
            {customerActivity.length === 0 ? (
              <div className="text-center py-12 text-slate-500">No customer activity</div>
            ) : (
              customerActivity.map((cust) => (
                <motion.div
                  key={cust.phone}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`customer-${cust.phone}`}
                  className="bg-white rounded-xl border border-slate-200 overflow-hidden"
                >
                  {/* Customer header */}
                  <div className="px-4 py-3 bg-slate-50 border-b border-slate-100 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 bg-sky-100 rounded-full flex items-center justify-center">
                        <Users className="w-4 h-4 text-sky-600" />
                      </div>
                      <div>
                        <p className="font-semibold text-slate-900 text-sm">{cust.name}</p>
                        <p className="text-xs text-slate-500">{cust.phone}</p>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Badge className="bg-sky-100 text-sky-700 text-xs">{cust.bookings.length} bookings</Badge>
                      <Badge className="bg-purple-100 text-purple-700 text-xs">{cust.orders.length} orders</Badge>
                    </div>
                  </div>
                  
                  <div className="p-3 space-y-2">
                    {/* Bookings */}
                    {cust.bookings.slice(0, 5).map((b) => (
                      <div key={b.id} className="flex items-center justify-between text-sm p-2 bg-sky-50/50 rounded-lg">
                        <div className="flex items-center gap-2 min-w-0">
                          <CalendarIcon className="w-3.5 h-3.5 text-sky-500 shrink-0" />
                          <span className="truncate text-slate-700">
                            {b.service_type} ({b.tank_size}) — {b.date}
                          </span>
                        </div>
                        {getStatusBadge(b.status)}
                      </div>
                    ))}
                    {cust.bookings.length > 5 && (
                      <p className="text-xs text-slate-400 text-center">+{cust.bookings.length - 5} more bookings</p>
                    )}
                    
                    {/* Orders */}
                    {cust.orders.map((o) => (
                      <div key={o.id} className="flex items-center justify-between text-sm p-2 bg-purple-50/50 rounded-lg">
                        <div className="flex items-center gap-2 min-w-0">
                          <ShoppingCart className="w-3.5 h-3.5 text-purple-500 shrink-0" />
                          <span className="truncate text-slate-700">
                            {(o.items || []).map(it => `${it.name} x${it.quantity}`).join(', ')} — ₹{o.total}
                          </span>
                        </div>
                        {getStatusBadge(o.status)}
                      </div>
                    ))}
                  </div>
                </motion.div>
              ))
            )}
          </TabsContent>

          <TabsContent value="reviews" className="space-y-4">
            {reviews.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                No reviews yet
              </div>
            ) : (
              reviews.map((review) => (
                <motion.div
                  key={review.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`review-item-${review.id}`}
                  className="bg-white rounded-xl p-4 border border-slate-200"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="font-semibold text-slate-900">{review.user_name}</h3>
                        {getStatusBadge(review.status)}
                      </div>
                      <div className="flex items-center gap-1 mb-2">
                        {[1, 2, 3, 4, 5].map((star) => (
                          <Star
                            key={star}
                            className={`w-4 h-4 ${
                              star <= review.rating
                                ? 'fill-amber-400 text-amber-400'
                                : 'text-slate-300'
                            }`}
                          />
                        ))}
                      </div>
                      <p className="text-sm text-slate-700">{review.feedback}</p>
                      <p className="text-xs text-slate-400 mt-2">
                        {new Date(review.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    
                    {review.status === 'pending' && (
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          data-testid={`approve-review-${review.id}-btn`}
                          onClick={() => updateReviewStatus(review.id, 'approved')}
                          className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full"
                        >
                          <CheckCircle className="w-4 h-4" />
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          data-testid={`reject-review-${review.id}-btn`}
                          onClick={() => updateReviewStatus(review.id, 'rejected')}
                          className="rounded-full"
                        >
                          <XCircle className="w-4 h-4" />
                        </Button>
                      </div>
                    )}
                  </div>
                </motion.div>
              ))
            )}
          </TabsContent>
        </Tabs>
      </div>

      {/* Reschedule Dialog */}
      <Dialog open={rescheduleDialog} onOpenChange={setRescheduleDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Reschedule Booking</DialogTitle>
            <DialogDescription>
              Select a new date and time for this booking.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="bg-slate-50 rounded-xl p-4">
              <Calendar
                mode="single"
                selected={rescheduleDate}
                onSelect={(date) => {
                  setRescheduleDate(date);
                  if (date) fetchAvailability(date);
                }}
                fromDate={new Date()}
                className="mx-auto"
              />
            </div>
            
            {rescheduleDate && availableSlots.length > 0 && (
              <div>
                <label className="text-sm font-medium text-slate-700 mb-2 block">
                  Available Time Slots
                </label>
                <Select value={rescheduleTime} onValueChange={setRescheduleTime}>
                  <SelectTrigger data-testid="reschedule-time-select">
                    <SelectValue placeholder="Select time" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableSlots.map((slot) => (
                      <SelectItem key={slot} value={slot}>
                        {slot}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}
            
            {rescheduleDate && availableSlots.length === 0 && (
              <p className="text-sm text-red-500 text-center">
                No slots available for this date
              </p>
            )}
          </div>
          
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setRescheduleDialog(false)}
            >
              Cancel
            </Button>
            <Button
              data-testid="confirm-reschedule-btn"
              onClick={handleReschedule}
              disabled={!rescheduleDate || !rescheduleTime}
              className="bg-sky-600 hover:bg-sky-700"
            >
              Confirm Reschedule
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;
