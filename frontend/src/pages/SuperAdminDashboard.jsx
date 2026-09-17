import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { 
  LayoutDashboard, 
  Store,
  Users,
  BarChart3,
  Settings,
  Shield,
  CheckCircle2,
  Clock,
  AlertCircle,
  ChevronRight,
  TrendingUp,
  UserPlus
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const SuperAdminDashboard = () => {
  const { user, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalShops: 0,
    pendingShopRequests: 0,
    totalBookings: 0,
    totalOrders: 0
  });
  const [pendingRequests, setPendingRequests] = useState([]);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    try {
      const [statsRes, shopRequestsRes] = await Promise.all([
        axios.get(`${API}/admin/stats`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/role-requests/shop`, { headers: getAuthHeaders() }).catch(() => ({ data: [] }))
      ]);
      
      const statsData = statsRes.data;
      const shopRequests = shopRequestsRes.data || [];
      const pendingRequests = shopRequests.filter(r => r.status === 'pending');
      
      setStats({
        totalUsers: statsData.users || 0,
        totalShops: 0, // Would need a shops count endpoint
        pendingShopRequests: pendingRequests.length,
        totalBookings: statsData.bookings?.total || 0,
        totalOrders: statsData.orders?.total || 0
      });
      
      setPendingRequests(pendingRequests.slice(0, 5));
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    }
    setIsLoading(false);
  };

  const navItems = [
    { id: 'dashboard', title: 'Analytics Dashboard', icon: BarChart3, path: '/super-admin', color: 'bg-sky-600', desc: 'View detailed analytics' },
    { id: 'shops', title: 'Manage Shops', icon: Store, path: '/admin/shops', color: 'bg-emerald-600', desc: 'View all registered shops' },
    { id: 'shop-requests', title: 'Shop Requests', icon: UserPlus, path: '/admin/shop-requests', color: 'bg-amber-600', desc: `${stats.pendingShopRequests} pending`, highlight: stats.pendingShopRequests > 0 },
    { id: 'users', title: 'Global Users', icon: Users, path: '/admin/users', color: 'bg-purple-600', desc: 'Manage all platform users' },
    { id: 'analytics', title: 'Platform Analytics', icon: TrendingUp, path: '/admin/analytics', color: 'bg-rose-600', desc: 'Revenue & growth metrics' },
    { id: 'settings', title: 'System Settings', icon: Settings, path: '/admin/settings', color: 'bg-slate-700', desc: 'Platform configuration' },
  ];

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-purple-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-900 to-purple-900">
      <CommonHeader 
        title="Super Admin" 
        subtitle="Platform Control Center" 
        variant="dark"
      />
      
      <div className="max-w-6xl mx-auto p-6 space-y-6">
        {/* Welcome Banner */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-gradient-to-r from-purple-600 to-indigo-600 rounded-2xl p-6 text-white shadow-xl"
        >
          <div className="flex items-center gap-3 mb-2">
            <Shield className="w-8 h-8" />
            <div>
              <h2 className="text-xl font-bold">Welcome, {user?.name?.split(' ')[0]}</h2>
              <p className="text-purple-200">Super Administrator Access</p>
            </div>
          </div>
          
          {/* Stats Row */}
          <div className="grid grid-cols-4 gap-4 mt-6">
            <div className="bg-white/10 rounded-xl p-4 backdrop-blur-sm">
              <p className="text-3xl font-bold">{stats.totalUsers}</p>
              <p className="text-sm text-purple-200">Total Users</p>
            </div>
            <div className="bg-white/10 rounded-xl p-4 backdrop-blur-sm">
              <p className="text-3xl font-bold">{stats.totalBookings}</p>
              <p className="text-sm text-purple-200">Total Bookings</p>
            </div>
            <div className="bg-white/10 rounded-xl p-4 backdrop-blur-sm">
              <p className="text-3xl font-bold">{stats.totalOrders}</p>
              <p className="text-sm text-purple-200">Total Orders</p>
            </div>
            <div className={`rounded-xl p-4 backdrop-blur-sm ${stats.pendingShopRequests > 0 ? 'bg-amber-500/30 ring-2 ring-amber-400' : 'bg-white/10'}`}>
              <p className="text-3xl font-bold">{stats.pendingShopRequests}</p>
              <p className="text-sm text-purple-200">Pending Requests</p>
            </div>
          </div>
        </motion.div>

        {/* Quick Actions Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {navItems.map((item, index) => (
            <motion.button
              key={item.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              onClick={() => navigate(item.path)}
              data-testid={`superadmin-nav-${item.id}`}
              className={`bg-white/10 backdrop-blur-sm rounded-xl p-5 border border-white/10 hover:bg-white/20 transition-all text-left ${item.highlight ? 'ring-2 ring-amber-400' : ''}`}
            >
              <div className={`w-12 h-12 ${item.color} rounded-xl flex items-center justify-center mb-3 shadow-lg`}>
                <item.icon className="w-6 h-6 text-white" />
              </div>
              <h3 className="font-semibold text-white">{item.title}</h3>
              <p className="text-sm text-white/60 mt-1">{item.desc}</p>
            </motion.button>
          ))}
        </div>

        {/* Pending Shop Requests */}
        {pendingRequests.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
          >
            <Card className="bg-white/10 backdrop-blur-sm border-white/10">
              <CardHeader className="pb-3">
                <CardTitle className="text-lg flex items-center gap-2 text-white">
                  <AlertCircle className="w-5 h-5 text-amber-400" />
                  Pending Shop Registration Requests
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {pendingRequests.map((request) => (
                    <div
                      key={request.id}
                      onClick={() => navigate('/admin/shop-requests')}
                      className="flex items-center justify-between p-4 bg-white/5 rounded-xl cursor-pointer hover:bg-white/10 transition-all"
                    >
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-white">{request.shop_name}</span>
                          <Badge className="bg-amber-500/20 text-amber-300 border-amber-500/30">Pending</Badge>
                        </div>
                        <p className="text-sm text-white/60 mt-1">
                          Owner: {request.user_name} • {request.user_phone}
                        </p>
                      </div>
                      <ChevronRight className="w-5 h-5 text-white/40" />
                    </div>
                  ))}
                </div>
                <Button
                  onClick={() => navigate('/admin/shop-requests')}
                  variant="outline"
                  className="w-full mt-4 border-white/20 text-white hover:bg-white/10"
                >
                  View All Requests
                </Button>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {/* Quick Stats Cards */}
        <div className="grid grid-cols-2 gap-4">
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 }}
          >
            <Card className="bg-white/10 backdrop-blur-sm border-white/10">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-white/60">Platform Revenue</p>
                    <p className="text-2xl font-bold text-white mt-1">Coming Soon</p>
                  </div>
                  <div className="w-12 h-12 bg-emerald-500/20 rounded-xl flex items-center justify-center">
                    <TrendingUp className="w-6 h-6 text-emerald-400" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 }}
          >
            <Card className="bg-white/10 backdrop-blur-sm border-white/10">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-white/60">Active Shops</p>
                    <p className="text-2xl font-bold text-white mt-1">1</p>
                  </div>
                  <div className="w-12 h-12 bg-sky-500/20 rounded-xl flex items-center justify-center">
                    <Store className="w-6 h-6 text-sky-400" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default SuperAdminDashboard;
