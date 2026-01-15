import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Calendar } from '@/components/ui/calendar';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { toast } from 'sonner';
import { format, addDays, isBefore, startOfDay } from 'date-fns';
import { 
  ArrowLeft, 
  ArrowRight, 
  Droplets, 
  Wrench, 
  Check,
  Clock
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const BookServicePage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [serviceType, setServiceType] = useState('');
  const [tankSize, setTankSize] = useState('');
  const [selectedDate, setSelectedDate] = useState(null);
  const [timeSlot, setTimeSlot] = useState('');
  const [notes, setNotes] = useState('');
  const [availableSlots, setAvailableSlots] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const services = [
    {
      id: 'setup',
      title: 'Aquarium Setup',
      description: 'New tank setup, cycling, and initial fish introduction',
      icon: Droplets,
      prices: {
        small: '₹2,000 - ₹3,500',
        medium: '₹4,000 - ₹6,500',
        large: '₹7,000 - ₹12,000'
      }
    },
    {
      id: 'maintenance',
      title: 'Aquarium Maintenance',
      description: 'Regular cleaning, water changes, and health checks',
      icon: Wrench,
      prices: {
        small: '₹500 - ₹800',
        medium: '₹1,000 - ₹1,500',
        large: '₹2,000 - ₹3,000'
      }
    }
  ];

  const tankSizes = [
    { id: 'small', label: 'Small', description: 'Up to 50 liters' },
    { id: 'medium', label: 'Medium', description: '50-200 liters' },
    { id: 'large', label: 'Large', description: '200+ liters' }
  ];

  useEffect(() => {
    if (selectedDate) {
      fetchAvailability(format(selectedDate, 'yyyy-MM-dd'));
    }
  }, [selectedDate]);

  const fetchAvailability = async (date) => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/availability?date=${date}`, {
        headers: getAuthHeaders()
      });
      setAvailableSlots(response.data.available_slots);
    } catch (error) {
      console.error('Error fetching availability:', error);
      setAvailableSlots([]);
    }
    setIsLoading(false);
  };

  const handleSubmit = async () => {
    if (!serviceType || !tankSize || !selectedDate || !timeSlot) {
      toast.error('Please complete all required fields');
      return;
    }

    setIsSubmitting(true);
    try {
      await axios.post(`${API}/bookings`, {
        service_type: serviceType,
        tank_size: tankSize,
        date: format(selectedDate, 'yyyy-MM-dd'),
        time_slot: timeSlot,
        notes
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Booking request submitted successfully!');
      navigate('/');
    } catch (error) {
      console.error('Booking error:', error);
      toast.error(error.response?.data?.detail || 'Failed to submit booking');
    }
    setIsSubmitting(false);
  };

  const canProceed = () => {
    if (step === 1) return serviceType && tankSize;
    if (step === 2) return selectedDate && timeSlot;
    return true;
  };

  const getSelectedService = () => services.find(s => s.id === serviceType);
  const getPriceRange = () => {
    const service = getSelectedService();
    return service?.prices[tankSize] || '';
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-lg mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => step > 1 ? setStep(step - 1) : navigate('/')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex-1">
            <h1 className="font-heading font-semibold text-slate-900">Book Service</h1>
            <p className="text-xs text-slate-500">Step {step} of 3</p>
          </div>
        </div>
        {/* Progress bar */}
        <div className="h-1 bg-slate-100">
          <div 
            className="h-full bg-sky-600 transition-all duration-300"
            style={{ width: `${(step / 3) * 100}%` }}
          />
        </div>
      </header>

      <div className="max-w-lg mx-auto p-6">
        <AnimatePresence mode="wait">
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
                <div className="space-y-3">
                  {services.map((service) => (
                    <button
                      key={service.id}
                      data-testid={`service-${service.id}-btn`}
                      onClick={() => setServiceType(service.id)}
                      className={`w-full text-left p-4 rounded-2xl border-2 transition-all duration-200 ${
                        serviceType === service.id
                          ? 'border-sky-500 bg-sky-50'
                          : 'border-slate-200 bg-white hover:border-slate-300'
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                          serviceType === service.id ? 'bg-sky-600' : 'bg-slate-100'
                        }`}>
                          <service.icon className={`w-5 h-5 ${
                            serviceType === service.id ? 'text-white' : 'text-slate-600'
                          }`} />
                        </div>
                        <div className="flex-1">
                          <h3 className="font-medium text-slate-900">{service.title}</h3>
                          <p className="text-sm text-slate-500">{service.description}</p>
                        </div>
                        {serviceType === service.id && (
                          <Check className="w-5 h-5 text-sky-600" />
                        )}
                      </div>
                    </button>
                  ))}
                </div>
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

              {serviceType && tankSize && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="bg-sky-50 rounded-xl p-4 border border-sky-200"
                >
                  <p className="text-sm text-slate-600">Estimated Price Range</p>
                  <p className="font-heading font-semibold text-sky-700 text-lg">
                    {getPriceRange()}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    Payment is collected after service completion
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
                    onSelect={setSelectedDate}
                    disabled={(date) => isBefore(date, startOfDay(new Date()))}
                    fromDate={new Date()}
                    toDate={addDays(new Date(), 30)}
                    className="mx-auto"
                    data-testid="booking-calendar"
                  />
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
                  ) : availableSlots.length === 0 ? (
                    <div className="text-center py-8 text-slate-500">
                      No slots available for this date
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
                      {getSelectedService()?.title}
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
                <div className="border-t border-slate-100 pt-4">
                  <p className="text-sm text-slate-500">Estimated Price</p>
                  <p className="font-heading font-semibold text-sky-700 text-lg">
                    {getPriceRange()}
                  </p>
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
      </div>
    </div>
  );
};

export default BookServicePage;
