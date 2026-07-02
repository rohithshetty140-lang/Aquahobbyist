import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import BottomNav from '@/components/customer/BottomNav';
import { Calendar, Wrench, Truck, ChevronRight, Clock, CalendarCheck, ArrowLeft, Check, X, RotateCcw } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ActivityHistoryPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [activities, setActivities] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState('all');

  const filters = [
    { id: 'all', label: 'All' },
    { id: 'bookings', label: 'Bookings' },
    { id: 'amc', label: 'AMC' },
    { id: 'deliveries', label: 'Deliveries' },
    { id: 'completed', label: 'Completed' },
    { id: 'cancelled', label: 'Cancelled' },
  ];

  useEffect(() => {
    fetchActivities();
  }, []);

  const fetchActivities = async () => {
    setIsLoading(true);
    try {
      const [bookingsRes, ordersRes, amcRes] = await Promise.all([
        axios.get(`${API}/bookings`, { headers: getAuthHeaders() }),
        axios.get(`${API}/orders`, { headers: getAuthHeaders() }),
        axios.get(`${API}/my-amc`, { headers: getAuthHeaders() }).catch(() => ({ data: [] }))
      ]);

      const allActivities = [];

      // Service Bookings
      (bookingsRes.data || []).forEach(booking => {
        if (booking.is_amc) return; // Skip AMC bookings
        
        allActivities.push({
          id: booking.id,
          type: 'booking',
          title: booking.service_type === 'maintenance' ? 'Tank Maintenance' : 'Aquarium Setup',
          subtitle: booking.assigned_staff_name || 'Technician TBD',
          date: booking.date,
          time: booking.time_slot,
          status: booking.status,
          icon: Wrench,
          iconBg: 'bg-sky-100',
          iconColor: 'text-sky-600',
          created_at: booking.created_at,
        });
      });

      // AMC Visits
      (amcRes.data || []).forEach(plan => {
        (plan.visits || []).forEach(visit => {
          allActivities.push({
            id: visit.id,
            type: 'amc',
            title: `AMC Visit ${visit.visit_number || ''}`,
            subtitle: plan.plan_name || 'Annual Maintenance',
            date: visit.date,
            time: visit.time_slot,
            status: visit.status,
            icon: CalendarCheck,
            iconBg: 'bg-purple-100',
            iconColor: 'text-purple-600',
            created_at: visit.created_at || plan.created_at,
          });
        });
      });

      // Product Deliveries
      (ordersRes.data || []).forEach(order => {
        allActivities.push({
          id: order.id,
          type: 'delivery',
          title: 'Product Delivery',
          subtitle: `${order.items?.length || 0} items • ₹${order.total}`,
          status: order.status,
          icon: Truck,
          iconBg: 'bg-orange-100',
          iconColor: 'text-orange-600',
          created_at: order.created_at,
        });
      });

      // Sort by date (most recent first)
      allActivities.sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0));

      setActivities(allActivities);
    } catch (error) {
      console.error('Error fetching activities:', error);
    }
    setIsLoading(false);
  };

  const getStatusConfig = (status) => {
    const configs = {
      requested: { label: 'Requested', color: 'text-purple-600', bg: 'bg-purple-100', icon: Clock },
      confirmed: { label: 'Confirmed', color: 'text-emerald-600', bg: 'bg-emerald-100', icon: Check },
      in_progress: { label: 'In Progress', color: 'text-blue-600', bg: 'bg-blue-100', icon: Clock },
      completed: { label: 'Completed', color: 'text-slate-600', bg: 'bg-slate-100', icon: Check },
      cancelled: { label: 'Cancelled', color: 'text-red-600', bg: 'bg-red-100', icon: X },
      rescheduled: { label: 'Rescheduled', color: 'text-amber-600', bg: 'bg-amber-100', icon: RotateCcw },
      pending: { label: 'Processing', color: 'text-amber-600', bg: 'bg-amber-100', icon: Clock },
      shipped: { label: 'Shipped', color: 'text-sky-600', bg: 'bg-sky-100', icon: Truck },
      out_for_delivery: { label: 'Out for Delivery', color: 'text-orange-600', bg: 'bg-orange-100', icon: Truck },
      delivered: { label: 'Delivered', color: 'text-emerald-600', bg: 'bg-emerald-100', icon: Check },
    };
    return configs[status] || { label: status, color: 'text-slate-600', bg: 'bg-slate-100', icon: Clock };
  };

  const filteredActivities = activities.filter(activity => {
    if (activeFilter === 'all') return true;
    if (activeFilter === 'bookings') return activity.type === 'booking';
    if (activeFilter === 'amc') return activity.type === 'amc';
    if (activeFilter === 'deliveries') return activity.type === 'delivery';
    if (activeFilter === 'completed') return ['completed', 'delivered'].includes(activity.status);
    if (activeFilter === 'cancelled') return activity.status === 'cancelled';
    return true;
  });

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    
    if (date.toDateString() === today.toDateString()) return 'Today';
    if (date.toDateString() === tomorrow.toDateString()) return 'Tomorrow';
    return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  };

  const handleActivityClick = (activity) => {
    if (activity.type === 'delivery') {
      navigate('/store/orders');
    } else {
      navigate('/book?tab=history');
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
          <h1 className="text-lg font-bold text-slate-900">Activity History</h1>
        </div>

        {/* Filters */}
        <div className="px-4 pb-3 flex gap-2 overflow-x-auto hide-scrollbar">
          {filters.map((filter) => (
            <button
              key={filter.id}
              onClick={() => setActiveFilter(filter.id)}
              data-testid={`filter-${filter.id}`}
              className={`px-3 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-all ${
                activeFilter === filter.id
                  ? 'bg-slate-900 text-white'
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
          <div className="space-y-3">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="animate-pulse bg-white rounded-xl p-4 h-20"></div>
            ))}
          </div>
        ) : filteredActivities.length === 0 ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-white rounded-2xl p-8 shadow-sm border border-slate-100 text-center mt-4"
          >
            <div className="w-14 h-14 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-3">
              <Calendar className="w-7 h-7 text-slate-300" />
            </div>
            <h3 className="text-base font-semibold text-slate-800 mb-1">No activities found</h3>
            <p className="text-sm text-slate-400">
              {activeFilter === 'all' 
                ? "Your bookings, AMC visits and deliveries will appear here."
                : `No ${activeFilter} activities found.`}
            </p>
          </motion.div>
        ) : (
          <div className="space-y-2.5">
            {filteredActivities.map((activity, index) => {
              const statusConfig = getStatusConfig(activity.status);
              const StatusIcon = statusConfig.icon;
              
              return (
                <motion.div
                  key={`${activity.type}-${activity.id}`}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.03 }}
                  onClick={() => handleActivityClick(activity)}
                  data-testid={`activity-${activity.type}-${activity.id}`}
                  className="bg-white rounded-xl p-3.5 shadow-sm border border-slate-100 flex items-center gap-3 cursor-pointer active:scale-[0.99] transition-transform"
                >
                  {/* Icon */}
                  <div className={`w-10 h-10 ${activity.iconBg} rounded-xl flex items-center justify-center shrink-0`}>
                    <activity.icon className={`w-5 h-5 ${activity.iconColor}`} />
                  </div>
                  
                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-semibold text-slate-800 truncate">{activity.title}</h3>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${statusConfig.bg} ${statusConfig.color}`}>
                        {statusConfig.label}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 truncate">{activity.subtitle}</p>
                    {activity.date && (
                      <div className="flex items-center gap-2 mt-1 text-[11px] text-slate-400">
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3" />
                          {formatDate(activity.date)}
                        </span>
                        {activity.time && (
                          <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {activity.time}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                  
                  {/* Chevron */}
                  <ChevronRight className="w-4 h-4 text-slate-300 shrink-0" />
                </motion.div>
              );
            })}
          </div>
        )}
      </div>

      <BottomNav />
    </div>
  );
};

export default ActivityHistoryPage;
