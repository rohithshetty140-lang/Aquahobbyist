import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Calendar, Wrench, Truck, ChevronRight, Clock, MapPin, User, CalendarCheck } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const MyActivities = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [activities, setActivities] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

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

      // Running Bookings (status: requested, confirmed, rescheduled)
      const runningBookings = (bookingsRes.data || [])
        .filter(b => ['requested', 'confirmed', 'rescheduled'].includes(b.status) && !b.is_amc)
        .slice(0, 2);
      
      runningBookings.forEach(booking => {
        allActivities.push({
          id: booking.id,
          type: 'booking',
          title: booking.service_type === 'maintenance' ? 'Tank Maintenance' : 'Aquarium Setup',
          subtitle: booking.assigned_staff_name || 'Technician pending',
          date: booking.date,
          time: booking.time_slot,
          status: booking.status,
          statusColor: booking.status === 'confirmed' ? 'bg-emerald-500' : 'bg-amber-500',
          icon: Wrench,
          iconBg: 'bg-sky-100',
          iconColor: 'text-sky-600',
        });
      });

      // Running AMC Visits
      const amcPlans = amcRes.data || [];
      amcPlans.forEach(plan => {
        const upcomingVisits = (plan.visits || [])
          .filter(v => ['requested', 'confirmed', 'rescheduled'].includes(v.status))
          .slice(0, 1);
        
        upcomingVisits.forEach(visit => {
          allActivities.push({
            id: visit.id,
            type: 'amc',
            title: `AMC Visit ${visit.visit_number || ''}`,
            subtitle: plan.plan_name || 'Annual Maintenance',
            date: visit.date,
            time: visit.time_slot,
            status: visit.status,
            statusColor: 'bg-purple-500',
            icon: CalendarCheck,
            iconBg: 'bg-purple-100',
            iconColor: 'text-purple-600',
          });
        });
      });

      // Running Product Deliveries (status: pending, confirmed, shipped)
      const runningOrders = (ordersRes.data || [])
        .filter(o => ['pending', 'confirmed', 'shipped', 'out_for_delivery'].includes(o.status))
        .slice(0, 1);
      
      runningOrders.forEach(order => {
        allActivities.push({
          id: order.id,
          type: 'delivery',
          title: 'Product Delivery',
          subtitle: `${order.items?.length || 0} items • ₹${order.total}`,
          status: order.status,
          statusColor: 'bg-orange-500',
          icon: Truck,
          iconBg: 'bg-orange-100',
          iconColor: 'text-orange-600',
        });
      });

      // Sort by date and limit to 3
      const sortedActivities = allActivities
        .sort((a, b) => {
          if (a.date && b.date) return new Date(a.date) - new Date(b.date);
          return 0;
        })
        .slice(0, 3);

      setActivities(sortedActivities);
    } catch (error) {
      console.error('Error fetching activities:', error);
    }
    setIsLoading(false);
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    
    if (date.toDateString() === today.toDateString()) return 'Today';
    if (date.toDateString() === tomorrow.toDateString()) return 'Tomorrow';
    return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
  };

  const getStatusLabel = (status) => {
    const statusMap = {
      requested: 'Requested',
      confirmed: 'Confirmed',
      rescheduled: 'Rescheduled',
      pending: 'Pending',
      shipped: 'Shipped',
      out_for_delivery: 'Out for Delivery',
    };
    return statusMap[status] || status;
  };

  if (isLoading) {
    return (
      <section className="px-6 py-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 w-32 bg-slate-200 rounded"></div>
          <div className="h-24 bg-slate-100 rounded-3xl"></div>
        </div>
      </section>
    );
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="px-6 py-6"
      data-testid="my-activities-section"
    >
      {/* Section Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-lg font-bold text-slate-800 tracking-tight">My Activities</h2>
          <p className="text-xs text-slate-400">Upcoming bookings & deliveries</p>
        </div>
        {activities.length > 0 && (
          <button
            onClick={() => navigate('/book?tab=history')}
            data-testid="view-all-activities"
            className="flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-slate-700"
          >
            View All
            <ChevronRight className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Activities List */}
      {activities.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-white rounded-3xl p-8 shadow-[0_8px_30px_rgba(0,0,0,0.03)] border border-slate-100 text-center"
          data-testid="empty-activities"
        >
          <div className="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Calendar className="w-8 h-8 text-slate-300" />
          </div>
          <h3 className="text-base font-semibold text-slate-700 mb-1">No upcoming activity</h3>
          <p className="text-sm text-slate-400 mb-5">
            Your bookings, AMC visits and product deliveries will appear here.
          </p>
          <button
            onClick={() => navigate('/book')}
            data-testid="book-service-cta"
            className="bg-slate-900 text-white px-6 py-3 rounded-full text-sm font-semibold hover:bg-slate-800 transition-colors active:scale-95"
          >
            Book Service
          </button>
        </motion.div>
      ) : (
        <div className="space-y-3">
          {activities.map((activity, index) => (
            <motion.div
              key={activity.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.1 * index }}
              onClick={() => {
                if (activity.type === 'delivery') navigate('/orders');
                else navigate('/book?tab=history');
              }}
              data-testid={`activity-card-${activity.id}`}
              className="bg-white rounded-2xl p-4 shadow-sm border border-slate-100 flex items-center gap-4 cursor-pointer active:scale-[0.98] transition-transform relative overflow-hidden"
            >
              {/* Status Indicator Bar */}
              <div className={`w-1 h-full absolute left-0 top-0 ${activity.statusColor}`} />
              
              {/* Icon */}
              <div className={`w-12 h-12 ${activity.iconBg} rounded-xl flex items-center justify-center shrink-0`}>
                <activity.icon className={`w-6 h-6 ${activity.iconColor}`} />
              </div>
              
              {/* Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold text-slate-800 truncate">{activity.title}</h3>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                    activity.status === 'confirmed' ? 'bg-emerald-100 text-emerald-700' :
                    activity.status === 'shipped' || activity.status === 'out_for_delivery' ? 'bg-orange-100 text-orange-700' :
                    'bg-amber-100 text-amber-700'
                  }`}>
                    {getStatusLabel(activity.status)}
                  </span>
                </div>
                <p className="text-sm text-slate-500 truncate">{activity.subtitle}</p>
                {activity.date && (
                  <div className="flex items-center gap-3 mt-1.5 text-xs text-slate-400">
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
              <ChevronRight className="w-5 h-5 text-slate-300 shrink-0" />
            </motion.div>
          ))}
        </div>
      )}
    </motion.section>
  );
};

export default MyActivities;
