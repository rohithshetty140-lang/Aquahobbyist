import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { 
  LayoutDashboard, 
  ShoppingCart,
  Calendar,
  Package,
  Boxes,
  ClipboardList,
  Camera,
  Users,
  UserPlus,
  Settings,
  ChevronRight,
  Clock,
  TrendingUp,
  DollarSign
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ShopDashboard = () => {
  const { user, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [stats, setStats] = useState({
    pendingBookings: 0,
    confirmedBookings: 0,
    pendingOrders: 0,
    pendingStaffRequests: 0,
    totalProducts: 0,
    lowStockProducts: 0
  });
  const [recentBookings, setRecentBookings] = useState([]);
  const [recentOrders, setRecentOrders] = useState([]);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    try {
      const [statsRes, bookingsRes, ordersRes, staffRequestsRes, productsRes] = await Promise.all([
        axios.get(`${API}/admin/stats`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/bookings`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/orders`, { headers: getAuthHeaders() }),
        axios.get(`${API}/shop-owner/staff-requests`, { headers: getAuthHeaders() }).catch(() => ({ data: [] })),
        axios.get(`${API}/admin/products`, { headers: getAuthHeaders() })
      ]);
      
      const bookings = bookingsRes.data || [];
      const orders = ordersRes.data || [];
      const staffRequests = staffRequestsRes.data || [];
      const products = productsRes.data || [];
      
      const pendingBookings = bookings.filter(b => b.status === 'requested' || b.status === 'rescheduled');
      const confirmedBookings = bookings.filter(b => b.status === 'confirmed');
      const pendingOrders = orders.filter(o => o.status === 'pending');
      const pendingStaffRequests = staffRequests.filter(r => r.status === 'pending');
      const lowStockProducts = products.filter(p => p.stock < 5 && p.is_active);
      
      setStats({
        pendingBookings: pendingBookings.length,
        confirmedBookings: confirmedBookings.length,
        pendingOrders: pendingOrders.length,
        pendingStaffRequests: pendingStaffRequests.length,
        totalProducts: products.length,
        lowStockProducts: lowStockProducts.length
      });
      
      setRecentBookings(pendingBookings.slice(0, 3));
      setRecentOrders(pendingOrders.slice(0, 3));
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    }
    setIsLoading(false);
  };

  const navItems = [
    { id: 'dashboard', title: 'Dashboard', icon: LayoutDashboard, path: '/admin', color: 'bg-sky-600' },
    { id: 'orders', title: 'Orders', icon: ShoppingCart, path: '/admin/orders', color: 'bg-emerald-600', badge: stats.pendingOrders },
    { id: 'bookings', title: 'Bookings', icon: Calendar, path: '/admin/bookings', color: 'bg-purple-600', badge: stats.pendingBookings },
    { id: 'products', title: 'Products', icon: Package, path: '/admin/products', color: 'bg-amber-600' },
    { id: 'inventory', title: 'Inventory', icon: Boxes, path: '/admin/inventory', color: 'bg-rose-600', badge: stats.lowStockProducts > 0 ? stats.lowStockProducts : null },
    { id: 'amc', title: 'AMC Plans', icon: ClipboardList, path: '/admin/amc', color: 'bg-indigo-600' },
    { id: 'gallery', title: 'Gallery', icon: Camera, path: '/admin/gallery', color: 'bg-pink-600' },
    { id: 'users', title: 'Users', icon: Users, path: '/admin/users', color: 'bg-teal-600' },
    { id: 'staff-requests', title: 'Staff Requests', icon: UserPlus, path: '/admin/staff-requests', color: 'bg-orange-600', badge: stats.pendingStaffRequests },
    { id: 'settings', title: 'Settings', icon: Settings, path: '/admin/settings', color: 'bg-slate-700' },
  ];

  const getStatusBadge = (status) => {
    const statusMap = {
      requested: { label: 'New', color: 'bg-amber-100 text-amber-700' },
      confirmed: { label: 'Confirmed', color: 'bg-emerald-100 text-emerald-700' },
      pending: { label: 'Pending', color: 'bg-amber-100 text-amber-700' },
      rescheduled: { label: 'Rescheduled', color: 'bg-sky-100 text-sky-700' },
    };
    const config = statusMap[status] || { label: status, color: 'bg-slate-100 text-slate-700' };
    return <Badge className={config.color}>{config.label}</Badge>;
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      <CommonHeader title="Shop Dashboard" subtitle="Manage your shop" />
      
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        {/* Stats Overview */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="grid grid-cols-2 md:grid-cols-4 gap-4"
        >
          <Card className="border-sky-200 bg-gradient-to-br from-sky-50 to-white">
            <CardContent className="pt-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-500">Pending Bookings</p>
                  <p className="text-2xl font-bold text-sky-700">{stats.pendingBookings}</p>
                </div>
                <Calendar className="w-8 h-8 text-sky-600" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="border-emerald-200 bg-gradient-to-br from-emerald-50 to-white">
            <CardContent className="pt-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-500">Pending Orders</p>
                  <p className="text-2xl font-bold text-emerald-700">{stats.pendingOrders}</p>
                </div>
                <ShoppingCart className="w-8 h-8 text-emerald-600" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="border-amber-200 bg-gradient-to-br from-amber-50 to-white">
            <CardContent className="pt-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-500">Staff Requests</p>
                  <p className="text-2xl font-bold text-amber-700">{stats.pendingStaffRequests}</p>
                </div>
                <UserPlus className="w-8 h-8 text-amber-600" />
              </div>
            </CardContent>
          </Card>
          
          <Card className={`${stats.lowStockProducts > 0 ? 'border-rose-200 bg-gradient-to-br from-rose-50 to-white' : 'border-slate-200'}`}>
            <CardContent className="pt-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-500">Low Stock Items</p>
                  <p className={`text-2xl font-bold ${stats.lowStockProducts > 0 ? 'text-rose-700' : 'text-slate-700'}`}>{stats.lowStockProducts}</p>
                </div>
                <Boxes className={`w-8 h-8 ${stats.lowStockProducts > 0 ? 'text-rose-600' : 'text-slate-600'}`} />
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Navigation Grid */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="grid grid-cols-2 md:grid-cols-5 gap-3"
        >
          {navItems.map((item, index) => (
            <button
              key={item.id}
              onClick={() => navigate(item.path)}
              data-testid={`shop-nav-${item.id}`}
              className="relative bg-white rounded-xl p-4 border border-slate-200 hover:shadow-md hover:border-sky-300 transition-all text-left group"
            >
              <div className={`w-10 h-10 ${item.color} rounded-lg flex items-center justify-center mb-2 shadow-sm group-hover:scale-110 transition-transform`}>
                <item.icon className="w-5 h-5 text-white" />
              </div>
              <h3 className="font-medium text-slate-800 text-sm">{item.title}</h3>
              {item.badge > 0 && (
                <Badge className="absolute top-2 right-2 bg-rose-500 text-white text-xs px-1.5">
                  {item.badge}
                </Badge>
              )}
            </button>
          ))}
        </motion.div>

        {/* Recent Activity */}
        <div className="grid md:grid-cols-2 gap-6">
          {/* Recent Bookings */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
          >
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-purple-600" />
                    Recent Bookings
                  </CardTitle>
                  <Button 
                    variant="ghost" 
                    size="sm" 
                    onClick={() => navigate('/admin/bookings')}
                    className="text-sky-600"
                  >
                    View All
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {recentBookings.length === 0 ? (
                  <p className="text-slate-500 text-sm py-4 text-center">No pending bookings</p>
                ) : (
                  <div className="space-y-3">
                    {recentBookings.map((booking) => (
                      <div
                        key={booking.id}
                        className="flex items-center justify-between p-3 bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100"
                        onClick={() => navigate('/admin/bookings')}
                      >
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-slate-800">{booking.user_name}</span>
                            {getStatusBadge(booking.status)}
                          </div>
                          <div className="flex items-center gap-2 mt-1 text-sm text-slate-500">
                            <Clock className="w-3 h-3" />
                            {booking.date} • {booking.time_slot}
                          </div>
                        </div>
                        <ChevronRight className="w-5 h-5 text-slate-400" />
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>

          {/* Recent Orders */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
          >
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <ShoppingCart className="w-5 h-5 text-emerald-600" />
                    Recent Orders
                  </CardTitle>
                  <Button 
                    variant="ghost" 
                    size="sm" 
                    onClick={() => navigate('/admin/orders')}
                    className="text-sky-600"
                  >
                    View All
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {recentOrders.length === 0 ? (
                  <p className="text-slate-500 text-sm py-4 text-center">No pending orders</p>
                ) : (
                  <div className="space-y-3">
                    {recentOrders.map((order) => (
                      <div
                        key={order.id}
                        className="flex items-center justify-between p-3 bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100"
                        onClick={() => navigate('/admin/orders')}
                      >
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-slate-800">{order.user_name}</span>
                            {getStatusBadge(order.status)}
                          </div>
                          <div className="flex items-center gap-2 mt-1 text-sm text-slate-500">
                            <DollarSign className="w-3 h-3" />
                            ₹{order.total}
                          </div>
                        </div>
                        <ChevronRight className="w-5 h-5 text-slate-400" />
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default ShopDashboard;
