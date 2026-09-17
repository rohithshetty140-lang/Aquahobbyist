import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import { Button } from '@/components/ui/button';
import { Calendar } from '@/components/ui/calendar';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { toast } from 'sonner';
import { format, addDays, isBefore, startOfDay, parseISO, getDay } from 'date-fns';
import { 
  ArrowLeft, 
  ArrowRight, 
  Droplets, 
  Wrench, 
  Check,
  Clock,
  Plus,
  Calendar as CalendarIcon,
  RefreshCw,
  X,
  CheckCircle,
  Star,
  ShoppingBag
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const WS_URL = process.env.REACT_APP_BACKEND_URL?.replace('https://', 'wss://').replace('http://', 'ws://');

// Map day names to day numbers (0 = Sunday, 1 = Monday, etc.)
const DAY_NAME_TO_NUMBER = {
  'Sunday': 0,
  'Monday': 1,
  'Tuesday': 2,
  'Wednesday': 3,
  'Thursday': 4,
  'Friday': 5,
  'Saturday': 6
};

const BookServicePage = () => {
  const { getAuthHeaders } = useAuth();
  const { currentShopId } = useShop();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('book');
  const wsRef = useRef(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [step, setStep] = useState(1);
  const [serviceType, setServiceType] = useState('');
  const [tankSize, setTankSize] = useState('');
  const [selectedDate, setSelectedDate] = useState(null);
  const [timeSlot, setTimeSlot] = useState('');
  const [notes, setNotes] = useState('');
  const [availableSlots, setAvailableSlots] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDayOff, setIsDayOff] = useState(false);
  
  // Slot settings for calendar
  const [slotSettings, setSlotSettings] = useState({
    working_days: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
    disabled_dates: []
  });
  
  // My Bookings state
  const [myBookings, setMyBookings] = useState([]);
  const [loadingBookings, setLoadingBookings] = useState(true);
  
  // Reschedule dialog
  const [rescheduleDialog, setRescheduleDialog] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [rescheduleDate, setRescheduleDate] = useState(null);
  const [rescheduleTime, setRescheduleTime] = useState('');
  const [rescheduleSlots, setRescheduleSlots] = useState([]);
  
  // Cancel confirmation
  const [cancelDialog, setCancelDialog] = useState(false);
  const [bookingToCancel, setBookingToCancel] = useState(null);
  
  // Review dialog
  const [reviewDialog, setReviewDialog] = useState(false);
  const [bookingToReview, setBookingToReview] = useState(null);
  const [reviewRating, setReviewRating] = useState(0);
  const [reviewFeedback, setReviewFeedback] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewedBookings, setReviewedBookings] = useState([]);
  
  // Dynamic services and extras
  const [services, setServices] = useState([]);
  const [extraCharges, setExtraCharges] = useState([]);
  const [selectedExtras, setSelectedExtras] = useState([]);
  const [tanks, setTanks] = useState([]);
  const [selectedTankId, setSelectedTankId] = useState('');
  const [loadingServices, setLoadingServices] = useState(true);
  
  // AMC state
  const [amcPlans, setAmcPlans] = useState([]);
  const [loadingAmc, setLoadingAmc] = useState(true);
  const [amcRescheduleDialog, setAmcRescheduleDialog] = useState(false);
  const [selectedAmcVisit, setSelectedAmcVisit] = useState(null);
  const [amcRescheduleDate, setAmcRescheduleDate] = useState(null);
  const [amcRescheduleTime, setAmcRescheduleTime] = useState('');
  const [amcRescheduleSlots, setAmcRescheduleSlots] = useState([]);
  
  // Post-booking shop prompt
  const [showShopPrompt, setShowShopPrompt] = useState(false);

  const serviceIcons = {
    'setup': Droplets,
    'maintenance': Wrench
  };

  const tankSizes = [
    { id: 'small', label: 'Small', description: 'Up to 50 liters' },
    { id: 'medium', label: 'Medium', description: '50-200 liters' },
    { id: 'large', label: 'Large', description: '200+ liters' }
  ];

  useEffect(() => {
    axios.get(`${API}/auth/tanks`, { headers: getAuthHeaders() }).then(r => setTanks(r.data)).catch(() => toast.error('Unable to load your tanks'));
    fetchMyBookings();
    fetchServicesAndExtras();
    fetchMyReviews();
    fetchSlotSettings();
    fetchAmcPlans();
    
    // Set up WebSocket connection for real-time updates
    const connectWebSocket = () => {
      if (WS_URL) {
        try {
          wsRef.current = new WebSocket(`${WS_URL}/ws/bookings`);
          
          wsRef.current.onopen = () => {
            console.log('WebSocket connected');
          };
          
          wsRef.current.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'booking_update') {
              fetchMyBookings(true);
              fetchAmcPlans(true);
              if (selectedDate) {
                fetchAvailability(format(selectedDate, 'yyyy-MM-dd'));
              }
            }
          };
          
          wsRef.current.onclose = () => {
            console.log('WebSocket disconnected, reconnecting...');
            setTimeout(connectWebSocket, 5000);
          };
          
          wsRef.current.onerror = () => {};
        } catch (e) {
          console.error('WebSocket connection error:', e);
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

  // Refetch slot settings when shop changes
  useEffect(() => {
    fetchSlotSettings();
  }, [currentShopId]);

  const handleManualRefresh = async () => {
    setIsRefreshing(true);
    await Promise.all([
      fetchMyBookings(),
      fetchSlotSettings(),
      fetchAmcPlans()
    ]);
    if (selectedDate) {
      await fetchAvailability(format(selectedDate, 'yyyy-MM-dd'));
    }
    setIsRefreshing(false);
    toast.success('Refreshed!');
  };

  const fetchAmcPlans = async (silent = false) => {
    if (!silent) setLoadingAmc(true);
    try {
      const response = await axios.get(`${API}/my-amc`, { headers: getAuthHeaders() });
      setAmcPlans(response.data);
    } catch (error) {
      console.error('Error fetching AMC:', error);
    }
    if (!silent) setLoadingAmc(false);
  };

  const fetchAmcRescheduleSlots = async (date) => {
    try {
      const response = await axios.get(`${API}/availability?date=${date}`, { headers: getAuthHeaders() });
      setAmcRescheduleSlots(response.data.available_slots || []);
    } catch (error) {
      setAmcRescheduleSlots([]);
    }
  };

  const handleAmcReschedule = async () => {
    if (!selectedAmcVisit || !amcRescheduleDate || !amcRescheduleTime) {
      toast.error('Please select date and time');
      return;
    }
    try {
      await axios.patch(`${API}/amc-visits/${selectedAmcVisit.id}/reschedule`, {
        new_date: format(amcRescheduleDate, 'yyyy-MM-dd'),
        new_time: amcRescheduleTime
      }, { headers: getAuthHeaders() });
      toast.success('AMC visit rescheduled!');
      setAmcRescheduleDialog(false);
      fetchAmcPlans();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to reschedule');
    }
  };

  const fetchSlotSettings = async () => {
    try {
      // Include shop context for shop-specific slot settings
      const headers = {};
      if (currentShopId) {
        headers['X-Shop-Id'] = currentShopId;
      }
      const response = await axios.get(`${API}/slot-settings`, { headers });
      setSlotSettings(response.data);
    } catch (error) {
      console.error('Error fetching slot settings:', error);
    }
  };

  // Check if a date is a working day
  const isWorkingDay = (date) => {
    const dayName = format(date, 'EEEE');
    return slotSettings.working_days.includes(dayName);
  };

  // Check if a date is blocked
  const isBlockedDate = (date) => {
    const dateStr = format(date, 'yyyy-MM-dd');
    return slotSettings.disabled_dates.includes(dateStr);
  };

  // Function to disable dates in calendar
  const isDateDisabled = (date) => {
    // Disable past dates
    if (isBefore(date, startOfDay(new Date()))) return true;
    // Disable non-working days
    if (!isWorkingDay(date)) return true;
    // Disable blocked dates
    if (isBlockedDate(date)) return true;
    return false;
  };

  useEffect(() => {
    if (selectedDate) {
      fetchAvailability(format(selectedDate, 'yyyy-MM-dd'));
    }
  }, [selectedDate]);

  const fetchMyBookings = async (silent = false) => {
    if (!silent) setLoadingBookings(true);
    try {
      const response = await axios.get(`${API}/bookings`, {
        headers: getAuthHeaders()
      });
      setMyBookings(response.data);
    } catch (error) {
      console.error('Error fetching bookings:', error);
    }
    if (!silent) setLoadingBookings(false);
  };

  const fetchMyReviews = async () => {
    try {
      const response = await axios.get(`${API}/reviews/my-reviewed-bookings`, {
        headers: getAuthHeaders()
      });
      setReviewedBookings(response.data);
    } catch (error) {
      console.error('Error fetching reviewed bookings:', error);
    }
  };

  const fetchServicesAndExtras = async () => {
    setLoadingServices(true);
    try {
      const [servicesRes, extrasRes] = await Promise.all([
        axios.get(`${API}/services`),
        axios.get(`${API}/extra-charges`)
      ]);
      setServices(servicesRes.data);
      setExtraCharges(extrasRes.data);
    } catch (error) {
      console.error('Error fetching services:', error);
    }
    setLoadingServices(false);
  };

  const fetchAvailability = async (date) => {
    setIsLoading(true);
    setIsDayOff(false);
    try {
      const response = await axios.get(`${API}/availability?date=${date}`, {
        headers: getAuthHeaders()
      });
      setAvailableSlots(response.data.available_slots);
      setIsDayOff(response.data.day_off || false);
    } catch (error) {
      console.error('Error fetching availability:', error);
      setAvailableSlots([]);
    }
    setIsLoading(false);
  };

  const fetchRescheduleSlots = async (date) => {
    try {
      const response = await axios.get(`${API}/availability?date=${format(date, 'yyyy-MM-dd')}`, {
        headers: getAuthHeaders()
      });
      setRescheduleSlots(response.data.available_slots);
    } catch (error) {
      setRescheduleSlots([]);
    }
  };

  const handleSubmit = async () => {
    if (!serviceType || !tankSize || !selectedDate || !timeSlot || !selectedTankId) {
      toast.error('Please complete all required fields');
      return;
    }

    setIsSubmitting(true);
    try {
      const endpoint = selectedExtras.length > 0 ? `${API}/bookings/with-extras` : `${API}/bookings`;
      await axios.post(endpoint, {
        service_type: serviceType,
        tank_id: selectedTankId,
        tank_size: tankSize,
        date: format(selectedDate, 'yyyy-MM-dd'),
        time_slot: timeSlot,
        notes,
        extra_charges: selectedExtras
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Booking request submitted successfully!');
      setServiceType('');
      setTankSize('');
      setSelectedDate(null);
      setTimeSlot('');
      setNotes('');
      setSelectedExtras([]);
      setStep(1);
      fetchMyBookings();
      setShowShopPrompt(true);
    } catch (error) {
      console.error('Booking error:', error);
      toast.error(error.response?.data?.detail || 'Failed to submit booking');
    }
    setIsSubmitting(false);
  };

  const handleReschedule = async () => {
    if (!rescheduleDate || !rescheduleTime) {
      toast.error('Please select date and time');
      return;
    }
    
    try {
      await axios.patch(`${API}/bookings/${selectedBooking.id}/reschedule`, {
        new_date: format(rescheduleDate, 'yyyy-MM-dd'),
        new_time: rescheduleTime
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Booking rescheduled successfully');
      setRescheduleDialog(false);
      fetchMyBookings();
    } catch (error) {
      console.error('Reschedule error:', error);
      toast.error(error.response?.data?.detail || 'Failed to reschedule');
    }
  };

  const handleCancel = async () => {
    try {
      await axios.patch(`${API}/bookings/${bookingToCancel.id}/cancel`, {}, {
        headers: getAuthHeaders()
      });
      toast.success('Booking cancelled');
      setCancelDialog(false);
      fetchMyBookings();
    } catch (error) {
      console.error('Cancel error:', error);
      toast.error(error.response?.data?.detail || 'Failed to cancel booking');
    }
  };

  const openRescheduleDialog = (booking) => {
    setSelectedBooking(booking);
    setRescheduleDate(null);
    setRescheduleTime('');
    setRescheduleSlots([]);
    setRescheduleDialog(true);
  };

  const openCancelDialog = (booking) => {
    setBookingToCancel(booking);
    setCancelDialog(true);
  };

  const openReviewDialog = (booking) => {
    setBookingToReview(booking);
    setReviewRating(0);
    setReviewFeedback('');
    setReviewDialog(true);
  };

  const handleSubmitReview = async () => {
    if (reviewRating === 0) {
      toast.error('Please select a rating');
      return;
    }
    if (!reviewFeedback.trim()) {
      toast.error('Please add your feedback');
      return;
    }

    setSubmittingReview(true);
    try {
      await axios.post(`${API}/reviews/booking`, {
        booking_id: bookingToReview.id,
        rating: reviewRating,
        feedback: reviewFeedback.trim()
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Thank you! Your review will be published after approval.');
      setReviewDialog(false);
      setReviewedBookings(prev => [...prev, bookingToReview.id]);
    } catch (error) {
      console.error('Review error:', error);
      toast.error(error.response?.data?.detail || 'Failed to submit review');
    }
    setSubmittingReview(false);
  };

  const canReview = (booking) => {
    return booking.status === 'completed' && !reviewedBookings.includes(booking.id);
  };

  const canProceed = () => {
    if (step === 1) return serviceType && tankSize && selectedTankId;
    if (step === 2) return selectedDate && timeSlot;
    return true;
  };

  const getSelectedService = () => services.find(s => s.service_key === serviceType);
  
  const getPriceRange = () => {
    const service = getSelectedService();
    if (!service) return '';
    if (service.price != null) return `₹${Number(service.price).toLocaleString('en-IN')}`;
    const pricing = service.pricing;
    const sizeMap = {
      'small': { min: pricing.small_min, max: pricing.small_max },
      'medium': { min: pricing.medium_min, max: pricing.medium_max },
      'large': { min: pricing.large_min, max: pricing.large_max }
    };
    const range = sizeMap[tankSize];
    if (!range) return '';
    return `₹${range.min.toLocaleString()} - ₹${range.max.toLocaleString()}`;
  };

  const getExtrasTotal = () => {
    return selectedExtras.reduce((total, extraId) => {
      const extra = extraCharges.find(e => e.id === extraId);
      return total + (extra?.price || 0);
    }, 0);
  };

  const getEstimatedTotal = () => {
    const service = getSelectedService();
    if (!service || !tankSize) return '';
    if (service.price != null) return `₹${(Number(service.price) + getExtrasTotal()).toLocaleString('en-IN')}`;
    const pricing = service.pricing;
    const sizeMap = {
      'small': { min: pricing.small_min, max: pricing.small_max },
      'medium': { min: pricing.medium_min, max: pricing.medium_max },
      'large': { min: pricing.large_min, max: pricing.large_max }
    };
    const range = sizeMap[tankSize];
    if (!range) return '';
    const extrasTotal = getExtrasTotal();
    return `₹${(range.min + extrasTotal).toLocaleString()} - ₹${(range.max + extrasTotal).toLocaleString()}`;
  };

  const toggleExtra = (extraId) => {
    setSelectedExtras(prev => 
      prev.includes(extraId) 
        ? prev.filter(id => id !== extraId)
        : [...prev, extraId]
    );
  };

  const getStatusBadge = (status) => {
    const styles = {
      requested: 'bg-amber-100 text-amber-700',
      confirmed: 'bg-emerald-100 text-emerald-700',
      completed: 'bg-sky-100 text-sky-700',
      cancelled: 'bg-red-100 text-red-700',
      rescheduled: 'bg-purple-100 text-purple-700'
    };
    return (
      <Badge className={`${styles[status] || 'bg-slate-100 text-slate-700'} capitalize`}>
        {status}
      </Badge>
    );
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'requested': return <Clock className="w-4 h-4 text-amber-600" />;
      case 'confirmed': return <CheckCircle className="w-4 h-4 text-emerald-600" />;
      case 'completed': return <Check className="w-4 h-4 text-sky-600" />;
      case 'cancelled': return <X className="w-4 h-4 text-red-600" />;
      case 'rescheduled': return <RefreshCw className="w-4 h-4 text-purple-600" />;
      default: return <Clock className="w-4 h-4 text-slate-400" />;
    }
  };

  const canModifyBooking = (status) => {
    return status === 'requested' || status === 'rescheduled';
  };

  const upcomingBookings = myBookings.filter(b => 
    ['requested', 'confirmed', 'rescheduled'].includes(b.status)
  );
  const pastBookings = myBookings.filter(b => 
    ['completed', 'cancelled'].includes(b.status)
  );

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-lg mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => {
              if (activeTab === 'book' && step > 1) {
                setStep(step - 1);
              } else {
                navigate('/');
              }
            }}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex-1">
            <h1 className="font-heading font-semibold text-slate-900">Book Service</h1>
            {activeTab === 'book' && (
              <p className="text-xs text-slate-500">Step {step} of 3</p>
            )}
          </div>
        </div>
        {/* Progress bar - only show when booking */}
        {activeTab === 'book' && (
          <div className="h-1 bg-slate-100">
            <div 
              className="h-full bg-sky-600 transition-all duration-300"
              style={{ width: `${(step / 3) * 100}%` }}
            />
          </div>
        )}
      </header>

      <div className="max-w-lg mx-auto p-6">
        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-6">
            <TabsTrigger value="book" data-testid="tab-book">
              <Plus className="w-4 h-4 mr-2" /> Book
            </TabsTrigger>
            <TabsTrigger value="bookings" data-testid="tab-bookings">
              <CalendarIcon className="w-4 h-4 mr-2" /> Bookings
            </TabsTrigger>
            <TabsTrigger value="amc" data-testid="tab-amc">
              <Star className="w-4 h-4 mr-2" /> AMC
            </TabsTrigger>
          </TabsList>

          {/* New Booking Tab */}
          <TabsContent value="book">
            <AnimatePresence mode="wait">
              {step === 1 && <div className="mb-5 space-y-2"><label htmlFor="booking-tank" className="text-sm font-medium">Selected tank</label>{tanks.length ? <select id="booking-tank" data-testid="booking-tank-select" value={selectedTankId} onChange={e => setSelectedTankId(e.target.value)} className="w-full min-w-0 border rounded-md p-3 bg-white"><option value="" disabled>Select one tank</option>{tanks.map(tank => <option key={tank.id} value={tank.id}>{tank.name}</option>)}</select> : <Button data-testid="booking-add-tank" variant="outline" onClick={() => navigate('/profile')}>Please add your tank first</Button>}</div>}
              {/* Step 1: Service Selection */}
              {step === 1 && (
                <motion.div
                  key="step1"
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  transition={{ duration: 0.3 }}
                  className="space-y-6"
                >
                  <div>
                    <h2 className="font-heading text-xl font-semibold text-slate-900 mb-4">
                      Select Service
                    </h2>
                    {loadingServices ? (
                      <div className="text-center py-8 text-slate-500">Loading services...</div>
                    ) : services.length === 0 ? (
                      <div className="text-center py-8 text-slate-500">No services available</div>
                    ) : (
                      <div className="space-y-3">
                        {services.map((service) => {
                          const Icon = serviceIcons[service.service_key] || Droplets;
                          return (
                            <button
                              key={service.id}
                              data-testid={`service-${service.service_key}-btn`}
                              onClick={() => setServiceType(service.service_key)}
                              className={`w-full text-left p-4 rounded-2xl border-2 transition-all duration-200 ${
                                serviceType === service.service_key
                                  ? 'border-sky-500 bg-sky-50'
                                  : 'border-slate-200 bg-white hover:border-slate-300'
                              }`}
                            >
                              <div className="flex items-start gap-3">
                                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                                  serviceType === service.service_key ? 'bg-sky-600' : 'bg-slate-100'
                                }`}>
                                  <Icon className={`w-5 h-5 ${
                                    serviceType === service.service_key ? 'text-white' : 'text-slate-600'
                                  }`} />
                                </div>
                                <div className="flex-1">
                                  <h3 className="font-medium text-slate-900">{service.name}</h3>
                                  <p className="text-sm text-slate-500">{service.description}</p>
                                </div>
                                {serviceType === service.service_key && (
                                  <Check className="w-5 h-5 text-sky-600" />
                                )}
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>

                  <div>
                    <h2 className="font-heading text-xl font-semibold text-slate-900 mb-4">
                      Tank Size
                    </h2>
                    <div className="grid grid-cols-3 gap-3">
                      {tankSizes.map((size) => (
                        <button
                          key={size.id}
                          data-testid={`tank-${size.id}-btn`}
                          onClick={() => setTankSize(size.id)}
                          className={`p-4 rounded-xl border-2 text-center transition-all duration-200 ${
                            tankSize === size.id
                              ? 'border-sky-500 bg-sky-50'
                              : 'border-slate-200 bg-white hover:border-slate-300'
                          }`}
                        >
                          <h3 className="font-medium text-slate-900">{size.label}</h3>
                          <p className="text-xs text-slate-500 mt-1">{size.description}</p>
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Extra Charges */}
                  {extraCharges.length > 0 && serviceType && tankSize && (
                    <div>
                      <h2 className="font-heading text-xl font-semibold text-slate-900 mb-4">
                        Optional Add-ons
                      </h2>
                      <div className="space-y-2">
                        {extraCharges.map((extra) => (
                          <button
                            key={extra.id}
                            data-testid={`extra-${extra.id}-btn`}
                            onClick={() => toggleExtra(extra.id)}
                            className={`w-full text-left p-3 rounded-xl border-2 transition-all duration-200 ${
                              selectedExtras.includes(extra.id)
                                ? 'border-emerald-500 bg-emerald-50'
                                : 'border-slate-200 bg-white hover:border-slate-300'
                            }`}
                          >
                            <div className="flex items-center justify-between">
                              <div>
                                <h3 className="font-medium text-slate-900">{extra.name}</h3>
                                <p className="text-xs text-slate-500">{extra.description}</p>
                              </div>
                              <div className="flex items-center gap-2">
                                <span className={`font-semibold ${
                                  selectedExtras.includes(extra.id) ? 'text-emerald-600' : 'text-slate-600'
                                }`}>
                                  +₹{extra.price.toLocaleString()}
                                </span>
                                {selectedExtras.includes(extra.id) && (
                                  <Check className="w-5 h-5 text-emerald-600" />
                                )}
                              </div>
                            </div>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {serviceType && tankSize && (
                    <motion.div
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="bg-sky-50 rounded-xl p-4 border border-sky-200"
                    >
                      <p className="text-sm text-slate-600">Estimated Price Range</p>
                      <p className="font-heading font-semibold text-sky-700 text-lg">
                        {getEstimatedTotal()}
                      </p>
                      {selectedExtras.length > 0 && (
                        <p className="text-xs text-slate-500 mt-1">
                          Includes {selectedExtras.length} add-on{selectedExtras.length > 1 ? 's' : ''} (+₹{getExtrasTotal().toLocaleString()})
                        </p>
                      )}
                      <p className="text-xs text-slate-500 mt-1">
                        Final price confirmed by admin after service
                      </p>
                    </motion.div>
                  )}
                </motion.div>
              )}

              {/* Step 2: Date & Time */}
              {step === 2 && (
                <motion.div
                  key="step2"
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  transition={{ duration: 0.3 }}
                  className="space-y-6"
                >
                  <div>
                    <h2 className="font-heading text-xl font-semibold text-slate-900 mb-4">
                      Select Date
                    </h2>
                    <div className="bg-white rounded-2xl border border-slate-200 p-4">
                      <Calendar
                        mode="single"
                        selected={selectedDate}
                        onSelect={(date) => {
                          setSelectedDate(date);
                          setTimeSlot(''); // Reset time slot when date changes
                        }}
                        disabled={isDateDisabled}
                        fromDate={new Date()}
                        toDate={addDays(new Date(), 30)}
                        className="mx-auto"
                        data-testid="booking-calendar"
                      />
                      <p className="text-xs text-slate-500 text-center mt-2">
                        Gray dates are unavailable (non-working days or blocked)
                      </p>
                    </div>
                  </div>

                  {selectedDate && (
                    <motion.div
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                    >
                      <h2 className="font-heading text-xl font-semibold text-slate-900 mb-4">
                        Available Time Slots
                      </h2>
                      {isLoading ? (
                        <div className="text-center py-8 text-slate-500">
                          Loading available slots...
                        </div>
                      ) : isDayOff ? (
                        <div className="text-center py-8">
                          <div className="bg-amber-50 rounded-xl p-4 border border-amber-200">
                            <p className="text-amber-700 font-medium">This day is unavailable</p>
                            <p className="text-amber-600 text-sm mt-1">Please select another date</p>
                          </div>
                        </div>
                      ) : availableSlots.length === 0 ? (
                        <div className="text-center py-8">
                          <div className="bg-slate-100 rounded-xl p-4">
                            <p className="text-slate-600">All slots are booked for this date</p>
                            <p className="text-slate-500 text-sm mt-1">Please try another date</p>
                          </div>
                        </div>
                      ) : (
                        <div className="grid grid-cols-2 gap-3">
                          {availableSlots.map((slot) => (
                            <button
                              key={slot}
                              data-testid={`slot-${slot.replace(/[:\s]/g, '-')}-btn`}
                              onClick={() => setTimeSlot(slot)}
                              className={`p-4 rounded-xl border-2 flex items-center justify-center gap-2 transition-all duration-200 ${
                                timeSlot === slot
                                  ? 'border-sky-500 bg-sky-50'
                                  : 'border-slate-200 bg-white hover:border-slate-300'
                              }`}
                            >
                              <Clock className={`w-4 h-4 ${
                                timeSlot === slot ? 'text-sky-600' : 'text-slate-400'
                              }`} />
                              <span className={timeSlot === slot ? 'text-sky-700' : 'text-slate-700'}>
                                {slot}
                              </span>
                            </button>
                          ))}
                        </div>
                      )}
                    </motion.div>
                  )}
                </motion.div>
              )}

              {/* Step 3: Review & Submit */}
              {step === 3 && (
                <motion.div
                  key="step3"
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -20 }}
                  transition={{ duration: 0.3 }}
                  className="space-y-6"
                >
                  <h2 className="font-heading text-xl font-semibold text-slate-900">
                    Review Your Booking
                  </h2>

                  <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="text-sm text-slate-500">Service</p>
                        <p className="font-medium text-slate-900">
                          {getSelectedService()?.name}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm text-slate-500">Tank Size</p>
                        <p className="font-medium text-slate-900 capitalize">{tankSize}</p>
                      </div>
                    </div>
                    <div className="border-t border-slate-100 pt-4">
                      <div className="flex justify-between">
                        <div>
                          <p className="text-sm text-slate-500">Date</p>
                          <p className="font-medium text-slate-900">
                            {selectedDate && format(selectedDate, 'EEEE, MMM d, yyyy')}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="text-sm text-slate-500">Time</p>
                          <p className="font-medium text-slate-900">{timeSlot}</p>
                        </div>
                      </div>
                    </div>
                    {selectedExtras.length > 0 && (
                      <div className="border-t border-slate-100 pt-4">
                        <p className="text-sm text-slate-500 mb-2">Add-ons</p>
                        <div className="space-y-1">
                          {selectedExtras.map(extraId => {
                            const extra = extraCharges.find(e => e.id === extraId);
                            return extra && (
                              <div key={extraId} className="flex justify-between text-sm">
                                <span className="text-slate-700">{extra.name}</span>
                                <span className="text-emerald-600">+₹{extra.price.toLocaleString()}</span>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}
                    <div className="border-t border-slate-100 pt-4">
                      <p className="text-sm text-slate-500">Estimated Price</p>
                      <p className="font-heading font-semibold text-sky-700 text-lg">
                        {getEstimatedTotal()}
                      </p>
                      <p className="text-xs text-slate-400 mt-1">Final price confirmed by admin</p>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="notes" className="text-slate-700">Additional Notes (Optional)</Label>
                    <Textarea
                      id="notes"
                      data-testid="booking-notes-input"
                      placeholder="Any specific requirements or information..."
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      className="bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl min-h-[100px]"
                    />
                  </div>

                  <div className="bg-amber-50 rounded-xl p-4 border border-amber-200">
                    <p className="text-sm text-amber-800">
                      Payment will be collected after service completion. Our team will confirm your booking shortly.
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Navigation Buttons */}
            <div className="mt-8 flex gap-4">
              {step < 3 ? (
                <Button
                  data-testid="next-step-btn"
                  onClick={() => setStep(step + 1)}
                  disabled={!canProceed()}
                  className="flex-1 h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-medium shadow-lg shadow-sky-600/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50 disabled:hover:scale-100"
                >
                  Continue
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              ) : (
                <Button
                  data-testid="submit-booking-btn"
                  onClick={handleSubmit}
                  disabled={isSubmitting}
                  className="flex-1 h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-medium shadow-lg shadow-sky-600/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50"
                >
                  {isSubmitting ? 'Submitting...' : 'Confirm Booking'}
                </Button>
              )}
            </div>
          </TabsContent>

          {/* AMC Tab */}
          <TabsContent value="amc" className="space-y-6">
            {loadingAmc ? (
              <div className="text-center py-12 text-slate-500">Loading AMC plans...</div>
            ) : amcPlans.length === 0 ? (
              <div className="text-center py-12">
                <Star className="w-12 h-12 text-slate-300 mx-auto mb-4" />
                <p className="text-slate-500 mb-2">No AMC Plans</p>
                <p className="text-sm text-slate-400">Annual Maintenance Contract plans will appear here once assigned by the admin.</p>
              </div>
            ) : (
              amcPlans.map((plan) => (
                <motion.div
                  key={plan.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`amc-plan-${plan.id}`}
                  className="bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-5 shadow-sm"
                >
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div>
                      <h3 className="font-heading font-semibold text-slate-900 capitalize">{plan.plan_name} Plan</h3>
                      <p className="text-sm text-slate-500">{plan.service_type} • {plan.tank_size} tank</p>
                    </div>
                    <Badge className={`${plan.status === 'active' ? 'bg-emerald-100 text-emerald-700' : plan.status === 'completed' ? 'bg-sky-100 text-sky-700' : 'bg-red-100 text-red-700'} capitalize`}>
                      {plan.status}
                    </Badge>
                  </div>

                  <div className="grid grid-cols-3 gap-3 mb-4">
                    <div className="bg-slate-50 rounded-xl p-3 text-center">
                      <p className="text-lg font-bold text-slate-900">{plan.total_visits}</p>
                      <p className="text-xs text-slate-500">Total Visits</p>
                    </div>
                    <div className="bg-emerald-50 rounded-xl p-3 text-center">
                      <p className="text-lg font-bold text-emerald-700">{plan.completed_visits || 0}</p>
                      <p className="text-xs text-slate-500">Completed</p>
                    </div>
                    <div className="bg-sky-50 rounded-xl p-3 text-center">
                      <p className="text-lg font-bold text-sky-700">{plan.total_visits - (plan.completed_visits || 0)}</p>
                      <p className="text-xs text-slate-500">Remaining</p>
                    </div>
                  </div>

                  {plan.next_visit && (
                    <div className="bg-sky-50 rounded-xl p-3 border border-sky-100 mb-3">
                      <p className="text-xs text-sky-600 font-medium mb-1">Next Visit</p>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2 text-sm text-slate-700">
                          <CalendarIcon className="w-4 h-4 text-sky-600" />
                          <span className="font-medium">{plan.next_visit.date}</span>
                          <span>at</span>
                          <span className="font-medium">{plan.next_visit.time_slot}</span>
                        </div>
                        {getStatusBadge(plan.next_visit.status)}
                      </div>
                    </div>
                  )}

                  {/* All visits */}
                  {plan.visits && plan.visits.length > 0 && (
                    <div>
                      <p className="text-sm font-medium text-slate-700 mb-2">All Visits</p>
                      <div className="space-y-2 max-h-60 overflow-y-auto">
                        {plan.visits.map((visit, idx) => (
                          <div key={visit.id} className="flex items-center justify-between p-2 bg-slate-50 rounded-lg text-sm">
                            <div className="flex items-center gap-2">
                              {getStatusIcon(visit.status)}
                              <span className="text-slate-600">Visit {visit.amc_visit_number || idx + 1}</span>
                              <span className="text-slate-500">{visit.date} • {visit.time_slot}</span>
                            </div>
                            <div className="flex items-center gap-2">
                              {getStatusBadge(visit.status)}
                              {['confirmed', 'rescheduled'].includes(visit.status) && (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  data-testid={`reschedule-amc-${visit.id}-btn`}
                                  onClick={() => {
                                    setSelectedAmcVisit(visit);
                                    setAmcRescheduleDate(null);
                                    setAmcRescheduleTime('');
                                    setAmcRescheduleSlots([]);
                                    setAmcRescheduleDialog(true);
                                  }}
                                  className="rounded-full h-7 text-xs"
                                >
                                  <RefreshCw className="w-3 h-3 mr-1" /> Reschedule
                                </Button>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {plan.notes && (
                    <p className="text-sm text-slate-500 mt-3 italic">Note: {plan.notes}</p>
                  )}
                </motion.div>
              ))
            )}
          </TabsContent>

          {/* My Bookings Tab */}
          <TabsContent value="bookings" className="space-y-6">
            {/* Refresh Button */}
            <div className="flex justify-end">
              <Button
                data-testid="refresh-bookings-btn"
                variant="outline"
                size="sm"
                onClick={handleManualRefresh}
                disabled={isRefreshing}
                className="rounded-full"
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${isRefreshing ? 'animate-spin' : ''}`} />
                {isRefreshing ? 'Refreshing...' : 'Refresh'}
              </Button>
            </div>
            
            {loadingBookings ? (
              <div className="text-center py-12 text-slate-500">
                Loading your bookings...
              </div>
            ) : myBookings.length === 0 ? (
              <div className="text-center py-12">
                <CalendarIcon className="w-12 h-12 text-slate-300 mx-auto mb-4" />
                <p className="text-slate-500 mb-4">No bookings yet</p>
                <Button
                  data-testid="make-first-booking-btn"
                  onClick={() => setActiveTab('book')}
                  className="bg-sky-600 hover:bg-sky-700 text-white rounded-full"
                >
                  Make Your First Booking
                </Button>
              </div>
            ) : (
              <>
                {/* Upcoming Bookings */}
                {upcomingBookings.length > 0 && (
                  <div>
                    <h2 className="font-heading text-lg font-semibold text-slate-900 mb-4">
                      Upcoming Bookings
                    </h2>
                    <div className="space-y-3">
                      {upcomingBookings.map((booking) => (
                        <motion.div
                          key={booking.id}
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          data-testid={`my-booking-${booking.id}`}
                          className="bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-4 shadow-sm"
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div className="flex items-center gap-3">
                              {getStatusIcon(booking.status)}
                              <div>
                                <div className="flex items-center gap-2 mb-1">
                                  <h3 className="font-medium text-slate-900 capitalize">
                                    {booking.service_type} Service
                                  </h3>
                                  {getStatusBadge(booking.status)}
                                </div>
                                <p className="text-sm text-slate-500">
                                  Tank: {booking.tank_size} • {booking.price_range}
                                </p>
                              </div>
                            </div>
                          </div>
                          
                          <div className="mt-3 pt-3 border-t border-slate-100">
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-2 text-sm text-slate-600">
                                <CalendarIcon className="w-4 h-4" />
                                <span className="font-medium">{booking.date}</span>
                                <span>at</span>
                                <span className="font-medium">{booking.time_slot}</span>
                              </div>
                            </div>
                            
                            {booking.notes && (
                              <p className="text-sm text-slate-500 mt-2 italic">
                                Note: {booking.notes}
                              </p>
                            )}
                            
                            {canModifyBooking(booking.status) && (
                              <div className="flex gap-2 mt-3">
                                <Button
                                  size="sm"
                                  variant="outline"
                                  data-testid={`reschedule-${booking.id}-btn`}
                                  onClick={() => openRescheduleDialog(booking)}
                                  className="rounded-full flex-1"
                                >
                                  <RefreshCw className="w-4 h-4 mr-1" /> Reschedule
                                </Button>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  data-testid={`cancel-${booking.id}-btn`}
                                  onClick={() => openCancelDialog(booking)}
                                  className="rounded-full text-red-600 hover:text-red-700 hover:bg-red-50"
                                >
                                  <X className="w-4 h-4 mr-1" /> Cancel
                                </Button>
                              </div>
                            )}
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Past Bookings */}
                {pastBookings.length > 0 && (
                  <div>
                    <h2 className="font-heading text-lg font-semibold text-slate-900 mb-4">
                      Past Bookings
                    </h2>
                    <div className="space-y-3">
                      {pastBookings.map((booking) => (
                        <motion.div
                          key={booking.id}
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          data-testid={`past-booking-${booking.id}`}
                          className="bg-white/60 backdrop-blur-md border border-slate-100 rounded-2xl p-4"
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div className="flex items-center gap-3">
                              {getStatusIcon(booking.status)}
                              <div>
                                <div className="flex items-center gap-2 mb-1">
                                  <h3 className="font-medium text-slate-700 capitalize">
                                    {booking.service_type} Service
                                  </h3>
                                  {getStatusBadge(booking.status)}
                                </div>
                                <p className="text-sm text-slate-500">
                                  Tank: {booking.tank_size} • {booking.date} at {booking.time_slot}
                                </p>
                              </div>
                            </div>
                            {canReview(booking) && (
                              <Button
                                size="sm"
                                data-testid={`review-${booking.id}-btn`}
                                onClick={() => openReviewDialog(booking)}
                                className="bg-amber-500 hover:bg-amber-600 text-white rounded-full"
                              >
                                <Star className="w-4 h-4 mr-1" /> Review
                              </Button>
                            )}
                            {reviewedBookings.includes(booking.id) && (
                              <span className="text-xs text-emerald-600 flex items-center gap-1">
                                <Check className="w-3 h-3" /> Reviewed
                              </span>
                            )}
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  </div>
                )}
              </>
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
              Select a new date and time for your booking.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="bg-slate-50 rounded-xl p-4">
              <Calendar
                mode="single"
                selected={rescheduleDate}
                onSelect={(date) => {
                  setRescheduleDate(date);
                  setRescheduleTime('');
                  if (date) fetchRescheduleSlots(date);
                }}
                disabled={isDateDisabled}
                fromDate={new Date()}
                toDate={addDays(new Date(), 30)}
                className="mx-auto"
              />
              <p className="text-xs text-slate-500 text-center mt-2">
                Gray dates are unavailable
              </p>
            </div>
            
            {rescheduleDate && rescheduleSlots.length > 0 && (
              <div>
                <label className="text-sm font-medium text-slate-700 mb-2 block">
                  Available Time Slots
                </label>
                <Select value={rescheduleTime} onValueChange={setRescheduleTime}>
                  <SelectTrigger data-testid="reschedule-time-select">
                    <SelectValue placeholder="Select time" />
                  </SelectTrigger>
                  <SelectContent>
                    {rescheduleSlots.map((slot) => (
                      <SelectItem key={slot} value={slot}>
                        {slot}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}
            
            {rescheduleDate && rescheduleSlots.length === 0 && (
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

      {/* Cancel Confirmation Dialog */}
      <Dialog open={cancelDialog} onOpenChange={setCancelDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Cancel Booking</DialogTitle>
            <DialogDescription>
              Are you sure you want to cancel this booking? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          
          {bookingToCancel && (
            <div className="py-4">
              <div className="bg-slate-50 rounded-xl p-4">
                <p className="font-medium text-slate-900 capitalize">
                  {bookingToCancel.service_type} Service ({bookingToCancel.tank_size})
                </p>
                <p className="text-sm text-slate-500 mt-1">
                  {bookingToCancel.date} at {bookingToCancel.time_slot}
                </p>
              </div>
            </div>
          )}
          
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setCancelDialog(false)}
            >
              Keep Booking
            </Button>
            <Button
              data-testid="confirm-cancel-btn"
              variant="destructive"
              onClick={handleCancel}
            >
              Yes, Cancel Booking
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Review Dialog */}
      <Dialog open={reviewDialog} onOpenChange={setReviewDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Review Your Experience</DialogTitle>
            <DialogDescription>
              Share your feedback about the service
            </DialogDescription>
          </DialogHeader>
          
          {bookingToReview && (
            <div className="space-y-4 py-4">
              <div className="bg-slate-50 rounded-xl p-4">
                <p className="font-medium text-slate-900 capitalize">
                  {bookingToReview.service_type} Service ({bookingToReview.tank_size})
                </p>
                <p className="text-sm text-slate-500 mt-1">
                  {bookingToReview.date} at {bookingToReview.time_slot}
                </p>
              </div>
              
              {/* Star Rating */}
              <div>
                <Label className="text-slate-700 mb-2 block">Rating</Label>
                <div className="flex gap-2 justify-center">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <button
                      key={star}
                      data-testid={`review-star-${star}-btn`}
                      onClick={() => setReviewRating(star)}
                      className="p-1 transition-transform hover:scale-110"
                    >
                      <Star
                        className={`w-8 h-8 transition-colors ${
                          star <= reviewRating
                            ? 'fill-amber-400 text-amber-400'
                            : 'text-slate-300'
                        }`}
                      />
                    </button>
                  ))}
                </div>
              </div>
              
              {/* Feedback */}
              <div className="space-y-2">
                <Label htmlFor="review-feedback" className="text-slate-700">Your Feedback</Label>
                <Textarea
                  id="review-feedback"
                  data-testid="review-feedback-input"
                  placeholder="Tell us about your experience..."
                  value={reviewFeedback}
                  onChange={(e) => setReviewFeedback(e.target.value)}
                  className="bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl min-h-[100px]"
                />
              </div>
            </div>
          )}
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setReviewDialog(false)}>
              Cancel
            </Button>
            <Button
              data-testid="submit-review-btn"
              onClick={handleSubmitReview}
              disabled={submittingReview || reviewRating === 0}
              className="bg-amber-500 hover:bg-amber-600"
            >
              {submittingReview ? 'Submitting...' : 'Submit Review'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Post-Booking Shop Prompt */}
      <Dialog open={showShopPrompt} onOpenChange={setShowShopPrompt}>
        <DialogContent className="sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>Booking Submitted!</DialogTitle>
            <DialogDescription>
              Would you like to add aquarium products for this service?
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="flex-col gap-2 sm:flex-col">
            <Button
              data-testid="go-to-shop-btn"
              onClick={() => { setShowShopPrompt(false); navigate('/shop'); }}
              className="w-full bg-purple-600 hover:bg-purple-700 text-white rounded-full"
            >
              <ShoppingBag className="w-4 h-4 mr-2" /> Browse Products
            </Button>
            <Button
              variant="outline"
              data-testid="skip-shop-btn"
              onClick={() => { setShowShopPrompt(false); setActiveTab('bookings'); }}
              className="w-full rounded-full"
            >
              Skip for Now
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* AMC Reschedule Dialog */}
      <Dialog open={amcRescheduleDialog} onOpenChange={setAmcRescheduleDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Reschedule AMC Visit</DialogTitle>
            <DialogDescription>
              Select a new date and time for this AMC visit.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="bg-slate-50 rounded-xl p-4">
              <Calendar
                mode="single"
                selected={amcRescheduleDate}
                onSelect={(date) => {
                  setAmcRescheduleDate(date);
                  setAmcRescheduleTime('');
                  if (date) fetchAmcRescheduleSlots(format(date, 'yyyy-MM-dd'));
                }}
                disabled={isDateDisabled}
                fromDate={new Date()}
                toDate={addDays(new Date(), 60)}
                className="mx-auto"
              />
            </div>
            
            {amcRescheduleDate && amcRescheduleSlots.length > 0 && (
              <div>
                <label className="text-sm font-medium text-slate-700 mb-2 block">
                  Available Time Slots
                </label>
                <Select value={amcRescheduleTime} onValueChange={setAmcRescheduleTime}>
                  <SelectTrigger data-testid="amc-reschedule-time-select">
                    <SelectValue placeholder="Select time" />
                  </SelectTrigger>
                  <SelectContent>
                    {amcRescheduleSlots.map((slot) => (
                      <SelectItem key={slot} value={slot}>{slot}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}
            
            {amcRescheduleDate && amcRescheduleSlots.length === 0 && (
              <p className="text-sm text-red-500 text-center">No slots available for this date</p>
            )}
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setAmcRescheduleDialog(false)}>Cancel</Button>
            <Button
              data-testid="confirm-amc-reschedule-btn"
              onClick={handleAmcReschedule}
              disabled={!amcRescheduleDate || !amcRescheduleTime}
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

export default BookServicePage;
