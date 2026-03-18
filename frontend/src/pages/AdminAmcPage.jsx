import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  Star, 
  Plus,
  Calendar,
  User,
  Check,
  Clock
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AdminAmcPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [amcPlans, setAmcPlans] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form state
  const [customerPhone, setCustomerPhone] = useState('');
  const [planName, setPlanName] = useState('monthly');
  const [totalVisits, setTotalVisits] = useState(12);
  const [serviceType, setServiceType] = useState('maintenance');
  const [tankSize, setTankSize] = useState('medium');
  const [startDate, setStartDate] = useState('');
  const [visitInterval, setVisitInterval] = useState(30);
  const [notes, setNotes] = useState('');

  useEffect(() => {
    fetchAmcPlans();
  }, []);

  const fetchAmcPlans = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/admin/amc`, { headers: getAuthHeaders() });
      setAmcPlans(response.data);
    } catch (error) {
      console.error('Error fetching AMC plans:', error);
    }
    setIsLoading(false);
  };

  const handleCreatePlan = async () => {
    if (!customerPhone || customerPhone.length !== 10) {
      toast.error('Enter a valid 10-digit customer phone');
      return;
    }
    if (!startDate) {
      toast.error('Select a start date');
      return;
    }

    setIsSubmitting(true);
    try {
      await axios.post(`${API}/admin/amc`, {
        customer_phone: customerPhone,
        plan_name: planName,
        total_visits: totalVisits,
        service_type: serviceType,
        tank_size: tankSize,
        start_date: startDate,
        visit_interval_days: visitInterval,
        notes
      }, { headers: getAuthHeaders() });
      
      toast.success('AMC plan created with scheduled visits!');
      setShowForm(false);
      resetForm();
      fetchAmcPlans();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create AMC plan');
    }
    setIsSubmitting(false);
  };

  const resetForm = () => {
    setCustomerPhone('');
    setPlanName('monthly');
    setTotalVisits(12);
    setServiceType('maintenance');
    setTankSize('medium');
    setStartDate('');
    setVisitInterval(30);
    setNotes('');
  };

  const planPresets = [
    { name: 'monthly', label: 'Monthly', visits: 12, interval: 30 },
    { name: 'quarterly', label: 'Quarterly', visits: 4, interval: 90 },
    { name: 'half-yearly', label: 'Half-Yearly', visits: 2, interval: 180 },
    { name: 'yearly', label: 'Yearly', visits: 1, interval: 365 },
    { name: 'custom', label: 'Custom', visits: 0, interval: 0 }
  ];

  const handlePresetSelect = (preset) => {
    setPlanName(preset.name);
    if (preset.name !== 'custom') {
      setTotalVisits(preset.visits);
      setVisitInterval(preset.interval);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => navigate('/admin')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-3 flex-1">
            <div className="w-10 h-10 bg-amber-500 rounded-xl flex items-center justify-center shadow-lg shadow-amber-500/30">
              <Star className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-xl font-bold text-slate-900">AMC Plans</h1>
          </div>
          <Button
            data-testid="create-amc-btn"
            onClick={() => setShowForm(!showForm)}
            className="rounded-full bg-amber-500 hover:bg-amber-600 text-white"
          >
            <Plus className="w-4 h-4 mr-2" /> New Plan
          </Button>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* Create Form */}
        {showForm && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white rounded-xl p-6 border border-slate-200 space-y-5"
          >
            <h2 className="font-heading text-lg font-semibold text-slate-900">Create AMC Plan</h2>

            <div className="space-y-2">
              <Label>Customer Phone Number</Label>
              <Input
                data-testid="amc-customer-phone"
                placeholder="10-digit phone"
                value={customerPhone}
                onChange={(e) => setCustomerPhone(e.target.value.replace(/\D/g, '').slice(0, 10))}
                maxLength={10}
              />
              <p className="text-xs text-slate-400">Customer must already have an account</p>
            </div>

            <div className="space-y-2">
              <Label>Plan Type</Label>
              <div className="flex flex-wrap gap-2">
                {planPresets.map((preset) => (
                  <button
                    key={preset.name}
                    data-testid={`plan-${preset.name}-btn`}
                    onClick={() => handlePresetSelect(preset)}
                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                      planName === preset.name
                        ? 'bg-amber-500 text-white'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Total Visits</Label>
                <Input
                  data-testid="amc-total-visits"
                  type="number"
                  min="1"
                  max="52"
                  value={totalVisits}
                  onChange={(e) => setTotalVisits(parseInt(e.target.value) || 1)}
                />
              </div>
              <div className="space-y-2">
                <Label>Days Between Visits</Label>
                <Input
                  data-testid="amc-visit-interval"
                  type="number"
                  min="1"
                  max="365"
                  value={visitInterval}
                  onChange={(e) => setVisitInterval(parseInt(e.target.value) || 1)}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Service Type</Label>
                <Select value={serviceType} onValueChange={setServiceType}>
                  <SelectTrigger data-testid="amc-service-type">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="maintenance">Maintenance</SelectItem>
                    <SelectItem value="setup">Setup</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Tank Size</Label>
                <Select value={tankSize} onValueChange={setTankSize}>
                  <SelectTrigger data-testid="amc-tank-size">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="small">Small</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="large">Large</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Start Date</Label>
              <Input
                data-testid="amc-start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                min={new Date().toISOString().split('T')[0]}
              />
            </div>

            <div className="space-y-2">
              <Label>Notes (Optional)</Label>
              <Textarea
                data-testid="amc-notes"
                placeholder="Special instructions..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="min-h-[80px]"
              />
            </div>

            <div className="flex gap-3">
              <Button
                data-testid="submit-amc-btn"
                onClick={handleCreatePlan}
                disabled={isSubmitting}
                className="flex-1 bg-amber-500 hover:bg-amber-600 text-white rounded-full"
              >
                {isSubmitting ? 'Creating...' : 'Create AMC Plan'}
              </Button>
              <Button
                variant="outline"
                onClick={() => { setShowForm(false); resetForm(); }}
                className="rounded-full"
              >
                Cancel
              </Button>
            </div>
          </motion.div>
        )}

        {/* Existing Plans */}
        {isLoading ? (
          <div className="text-center py-12 text-slate-500">Loading AMC plans...</div>
        ) : amcPlans.length === 0 ? (
          <div className="text-center py-12">
            <Star className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <h2 className="text-lg font-medium text-slate-600 mb-2">No AMC Plans</h2>
            <p className="text-sm text-slate-400">Create your first Annual Maintenance Contract</p>
          </div>
        ) : (
          amcPlans.map((plan) => (
            <motion.div
              key={plan.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              data-testid={`admin-amc-${plan.id}`}
              className="bg-white rounded-xl p-5 border border-slate-200"
            >
              <div className="flex flex-wrap items-start justify-between gap-3 mb-3">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="font-semibold text-slate-900 capitalize">{plan.plan_name} Plan</h3>
                    <Badge className={`capitalize ${
                      plan.status === 'active' ? 'bg-emerald-100 text-emerald-700' :
                      plan.status === 'completed' ? 'bg-sky-100 text-sky-700' :
                      'bg-red-100 text-red-700'
                    }`}>
                      {plan.status}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <User className="w-4 h-4" />
                    <span>{plan.customer_name} ({plan.customer_phone})</span>
                  </div>
                </div>
                <div className="text-right text-sm text-slate-500">
                  <div className="flex items-center gap-1">
                    <Calendar className="w-4 h-4" />
                    <span>Start: {plan.start_date}</span>
                  </div>
                  <p className="capitalize">{plan.service_type} • {plan.tank_size}</p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div className="bg-slate-50 rounded-lg p-3 text-center">
                  <p className="text-lg font-bold text-slate-900">{plan.total_visits}</p>
                  <p className="text-xs text-slate-500">Total</p>
                </div>
                <div className="bg-emerald-50 rounded-lg p-3 text-center">
                  <p className="text-lg font-bold text-emerald-700">{plan.completed_visits || 0}</p>
                  <p className="text-xs text-slate-500">Done</p>
                </div>
                <div className="bg-sky-50 rounded-lg p-3 text-center">
                  <p className="text-lg font-bold text-sky-700">{plan.total_visits - (plan.completed_visits || 0)}</p>
                  <p className="text-xs text-slate-500">Left</p>
                </div>
              </div>

              {plan.notes && (
                <p className="text-sm text-slate-500 mt-3 italic">Note: {plan.notes}</p>
              )}
            </motion.div>
          ))
        )}
      </div>
    </div>
  );
};

export default AdminAmcPage;
