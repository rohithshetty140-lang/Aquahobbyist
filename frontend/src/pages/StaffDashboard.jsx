import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth, ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN } from '@/context/AuthContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { 
  Briefcase, 
  Calendar, 
  Truck,
  Users,
  LayoutDashboard,
  Clock,
  CheckCircle2,
  AlertCircle,
  ChevronRight,
  MapPin,
  Phone
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const StaffDashboard = () => {
  const { user, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [stats, setStats] = useState({ assigned: 0, completed: 0, deliveries: 0, amcVisits: 0 });
  const [assignedJobs, setAssignedJobs] = useState([]);
  const [deliveries, setDeliveries] = useState([]);

  useEffect(() => {
    fetchStaffData();
  }, []);

  const fetchStaffData = async () => {
    setIsLoading(true);
    try {
      // Fetch assigned jobs (bookings assigned to this staff)
      const [bookingsRes, ordersRes] = await Promise.all([
        axios.get(`${API}/staff/assigned-bookings`, { headers: getAuthHeaders() }).catch(() => ({ data: [] })),
        axios.get(`${API}/v2/staff/orders`, { headers: getAuthHeaders() }).catch(() => ({ data: [] }))
      ]);
      
      const bookings = bookingsRes.data || [];
      const orders = ordersRes.data || [];
      
      // Separate service jobs from deliveries
      const serviceJobs = bookings.filter(b => b.status !== 'completed');
      const deliveryJobs = orders.filter(o => o.delivery_staff_id === user?.id);
      
      setAssignedJobs(serviceJobs.slice(0, 5));
      setDeliveries(deliveryJobs.slice(0, 5));
      
      setStats({
        assigned: serviceJobs.length,
        completed: bookings.filter(b => b.status === 'completed').length,
        deliveries: deliveryJobs.length,
        amcVisits: bookings.filter(b => b.is_amc).length
      });
    } catch (error) {
      console.error('Error fetching staff data:', error);
    }
    setIsLoading(false);
  };

  const navItems = [
    { id: 'jobs', title: 'Assigned Jobs', icon: Briefcase, path: '/staff/jobs', count: stats.assigned, color: 'bg-sky-600' },
    { id: 'amc', title: 'AMC Visits', icon: Calendar, path: '/staff/amc-visits', count: stats.amcVisits, color: 'bg-emerald-600' },
    { id: 'deliveries', title: 'Deliveries', icon: Truck, path: '/staff/deliveries', count: stats.deliveries, color: 'bg-amber-600' },
    { id: 'customers', title: 'Customers', icon: Users, path: '/staff/customers', color: 'bg-purple-600' },
  ];

  const getStatusBadge = (status) => {
    const statusMap = {
      requested: { label: 'Pending', color: 'bg-amber-100 text-amber-700' },
      confirmed: { label: 'Confirmed', color: 'bg-emerald-100 text-emerald-700' },
      in_progress: { label: 'In Progress', color: 'bg-sky-100 text-sky-700' },
      completed: { label: 'Completed', color: 'bg-slate-100 text-slate-700' },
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
      <CommonHeader title="Staff Dashboard" subtitle="Manage your assigned tasks" />
      
      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* Welcome Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-gradient-to-r from-sky-600 to-sky-700 rounded-2xl p-6 text-white shadow-lg"
        >
          <h2 className="text-xl font-bold">Welcome, {user?.name?.split(' ')[0]}!</h2>
          <p className="text-sky-100 mt-1">You have {stats.assigned} pending tasks today</p>
          <div className="flex gap-4 mt-4">
            <div className="bg-white/20 rounded-lg px-4 py-2">
              <p className="text-2xl font-bold">{stats.assigned}</p>
              <p className="text-xs text-sky-100">Assigned</p>
            </div>
            <div className="bg-white/20 rounded-lg px-4 py-2">
              <p className="text-2xl font-bold">{stats.completed}</p>
              <p className="text-xs text-sky-100">Completed</p>
            </div>
            <div className="bg-white/20 rounded-lg px-4 py-2">
              <p className="text-2xl font-bold">{stats.deliveries}</p>
              <p className="text-xs text-sky-100">Deliveries</p>
            </div>
          </div>
        </motion.div>

        {/* Quick Nav Grid */}
        <div className="grid grid-cols-2 gap-4">
          {navItems.map((item, index) => (
            <motion.button
              key={item.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              onClick={() => navigate(item.path)}
              data-testid={`staff-nav-${item.id}`}
              className="bg-white rounded-xl p-4 border border-slate-200 hover:shadow-md transition-all text-left"
            >
              <div className={`w-10 h-10 ${item.color} rounded-lg flex items-center justify-center mb-3`}>
                <item.icon className="w-5 h-5 text-white" />
              </div>
              <h3 className="font-semibold text-slate-800">{item.title}</h3>
              {item.count !== undefined && (
                <p className="text-sm text-slate-500">{item.count} pending</p>
              )}
            </motion.button>
          ))}
        </div>

        {/* Today's Jobs */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
        >
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-lg flex items-center gap-2">
                <Clock className="w-5 h-5 text-sky-600" />
                Today&apos;s Jobs
              </CardTitle>
            </CardHeader>
            <CardContent>
              {assignedJobs.length === 0 ? (
                <p className="text-slate-500 text-sm py-4 text-center">No jobs assigned for today</p>
              ) : (
                <div className="space-y-3">
                  {assignedJobs.map((job) => (
                    <div
                      key={job.id}
                      className="flex items-center justify-between p-3 bg-slate-50 rounded-lg"
                    >
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-slate-800">{job.user_name}</span>
                          {getStatusBadge(job.status)}
                        </div>
                        <div className="flex items-center gap-4 mt-1 text-sm text-slate-500">
                          <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {job.time_slot}
                          </span>
                          <span className="flex items-center gap-1">
                            <MapPin className="w-3 h-3" /> {job.service_address?.split(',')[0]}
                          </span>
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

        {/* Pending Deliveries */}
        {deliveries.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
          >
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg flex items-center gap-2">
                  <Truck className="w-5 h-5 text-amber-600" />
                  Pending Deliveries
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {deliveries.map((delivery) => (
                    <div
                      key={delivery.id}
                      className="flex items-center justify-between p-3 bg-slate-50 rounded-lg"
                    >
                      <div className="flex-1">
                        <span className="font-medium text-slate-800">{delivery.user_name}</span>
                        <div className="flex items-center gap-4 mt-1 text-sm text-slate-500">
                          <span className="flex items-center gap-1">
                            <Phone className="w-3 h-3" /> {delivery.user_phone}
                          </span>
                          <span>₹{delivery.products_total || delivery.total}</span>
                        </div>
                      </div>
                      <ChevronRight className="w-5 h-5 text-slate-400" />
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default StaffDashboard;
