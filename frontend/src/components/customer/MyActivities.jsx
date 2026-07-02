import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Calendar, Wrench, Truck, ChevronRight, Clock, CalendarCheck, ShoppingBag } from 'lucide-react';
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

      // Priority 1: Running Service Booking (status: confirmed, in_progress)
      const runningBookings = (bookingsRes.data || [])
        .filter(b => ['confirmed', 'in_progress'].includes(b.status) && !b.is_amc)
        .slice(0, 1);
      
      runningBookings.forEach(booking => {
        allActivities.push({
          id: booking.id,
          type: 'booking',
          priority: 1,
          title: booking.service_type === 'maintenance' ? 'Tank Maintenance' : 'Aquarium Setup',
          subtitle: booking.assigned_staff_name || 'Technician assigned',
          date: booking.date,
          time: booking.time_slot,
          status: 'running',
          statusLabel: 'In Progress',
          statusColor: 'bg-emerald-500',
          badgeBg: 'bg-emerald-100',
          badgeText: 'text-emerald-700',
          icon: Wrench,
          iconBg: 'bg-emerald-100',
          iconColor: 'text-emerald-600',
        });
      });

      // Priority 2: Upcoming Service Booking (status: requested, rescheduled)
      const upcomingBookings = (bookingsRes.data || [])
        .filter(b => ['requested', 'rescheduled'].includes(b.status) && !b.is_amc)
        .slice(0, 1);
      
      upcomingBookings.forEach(booking => {
        allActivities.push({
          id: booking.id,
          type: 'booking',
          priority: 2,
          title: booking.service_type === 'maintenance' ? 'Tank Maintenance' : 'Aquarium Setup',
          subtitle: booking.assigned_staff_name || 'Technician pending',
          date: booking.date,
          time: booking.time_slot,
          status: booking.status,
          statusLabel: booking.status === 'rescheduled' ? 'Rescheduled' : 'Requested',
          statusColor: 'bg-amber-500',
          badgeBg: 'bg-amber-100',
          badgeText: 'text-amber-700',
          icon: Wrench,
          iconBg: 'bg-sky-100',
          iconColor: 'text-sky-600',
        });
      });

      // Priority 3: AMC Visits (upcoming)
      const amcPlans = amcRes.data || [];
      amcPlans.forEach(plan => {
        const upcomingVisits = (plan.visits || [])
          .filter(v => ['requested', 'confirmed', 'rescheduled'].includes(v.status))
          .slice(0, 1);
        
        upcomingVisits.forEach(visit => {
          allActivities.push({
            id: visit.id,
            type: 'amc',
            priority: 3,
            title: `AMC Visit ${visit.visit_number || ''}`,
            subtitle: plan.plan_name || 'Annual Maintenance',
            date: visit.date,
            time: visit.time_slot,
            status: visit.status,
            statusLabel: visit.status === 'confirmed' ? 'Confirmed' : 'Scheduled',
            statusColor: 'bg-purple-500',
            badgeBg: 'bg-purple-100',
            badgeText: 'text-purple-700',
            icon: CalendarCheck,
            iconBg: 'bg-purple-100',
            iconColor: 'text-purple-600',
          });
        });
      });

      // Priority 4: Product Delivery (status: confirmed, shipped, out_for_delivery)
      const activeDeliveries = (ordersRes.data || [])
        .filter(o => ['confirmed', 'shipped', 'out_for_delivery'].includes(o.status))
        .slice(0, 1);
      
      activeDeliveries.forEach(order => {
        const statusLabels = {
          confirmed: 'Processing',
          shipped: 'Shipped',
          out_for_delivery: 'Out for Delivery'
        };
        allActivities.push({
          id: order.id,
          type: 'delivery',
          priority: 4,
          title: 'Product Delivery',
          subtitle: `${order.items?.length || 0} items • ₹${order.total}`,
          status: order.status,
          statusLabel: statusLabels[order.status] || 'Processing',
          statusColor: 'bg-orange-500',
          badgeBg: 'bg-orange-100',
          badgeText: 'text-orange-700',
          icon: Truck,
          iconBg: 'bg-orange-100',
          iconColor: 'text-orange-600',
        });
      });

      // Sort by priority and limit to 3
      const sortedActivities = allActivities
        .sort((a, b) => a.priority - b.priority)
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

  const handleActivityClick = (activity) => {
    if (activity.type === 'delivery') {
      navigate('/store/orders');
    } else {
      navigate('/book?tab=history');
    }
  };

  if (isLoading) {
    return (
      <section className="px-6 py-4">
        <div className="animate-pulse space-y-3">
          <div className="h-5 w-28 bg-slate-200 rounded"></div>
          <div className="h-20 bg-slate-100 rounded-2xl"></div>
        </div>
      </section>
    );
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="px-6 py-4"
      data-testid="my-activities-section"
    >
      {/* Section Header */}
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-base font-bold text-slate-800">My Activities</h2>
        <button
          onClick={() => navigate('/activity-history')}
          data-testid="view-all-activities"
          className="flex items-center gap-0.5 text-sm font-medium text-slate-500 hover:text-slate-700"
        >
          View All
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* Activities List */}
      {activities.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-white rounded-2xl p-6 shadow-sm border border-slate-100 text-center"
          data-testid="empty-activities"
        >
          <div className="w-14 h-14 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-3">
            <Calendar className="w-7 h-7 text-slate-300" />
          </div>
          <h3 className="text-sm font-semibold text-slate-700 mb-1">No upcoming activities</h3>
          <p className="text-xs text-slate-400 mb-4">
            Your bookings, AMC visits and deliveries will appear here.
          </p>
          <button
            onClick={() => navigate('/book')}
            data-testid="book-service-cta"
            className="bg-slate-900 text-white px-5 py-2.5 rounded-full text-sm font-semibold hover:bg-slate-800 transition-colors active:scale-95"
          >
            Book a Service
          </button>
        </motion.div>
      ) : (
        <div className="space-y-2.5">
          {activities.map((activity, index) => (
            <motion.div
              key={activity.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.1 * index }}
              onClick={() => handleActivityClick(activity)}
              data-testid={`activity-card-${activity.id}`}
              className="bg-white rounded-xl p-3.5 shadow-sm border border-slate-100 flex items-center gap-3 cursor-pointer active:scale-[0.98] transition-transform"
            >
              {/* Icon */}
              <div className={`w-10 h-10 ${activity.iconBg} rounded-xl flex items-center justify-center shrink-0`}>
                <activity.icon className={`w-5 h-5 ${activity.iconColor}`} />
              </div>
              
              {/* Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold text-slate-800 truncate">{activity.title}</h3>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${activity.badgeBg} ${activity.badgeText}`}>
                    {activity.statusLabel}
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
          ))}
        </div>
      )}
    </motion.section>
  );
};

export default MyActivities;
