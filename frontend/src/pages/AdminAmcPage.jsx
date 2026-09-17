import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppBack } from '@/hooks/useAppBack';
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
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  Star, 
  Plus,
  Calendar,
  User,
  Check,
  CheckCircle,
  Clock,
  Pencil,
  FileDown,
  X
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AdminAmcPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const back = useAppBack();
  const [isLoading, setIsLoading] = useState(true);
  const [amcPlans, setAmcPlans] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form state
  const [customerPhone, setCustomerPhone] = useState('');
  const [planName, setPlanName] = useState('monthly');
  const [totalVisits, setTotalVisits] = useState(12);
  const [pendingVisits, setPendingVisits] = useState(12);
  const [isExporting, setIsExporting] = useState(false);

  const exportPlans = async () => {
    setIsExporting(true);
    try {
      const response = await axios.get(`${API}/admin/amc/export`, { headers: getAuthHeaders(), responseType: 'blob' });
      const link = document.createElement('a');
      link.href = URL.createObjectURL(response.data);
      link.download = `amc-contracts-${new Date().toISOString().slice(0, 10)}.xlsx`;
      link.click();
      URL.revokeObjectURL(link.href);
      toast.success('AMC contracts exported');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Export failed');
    }
    setIsExporting(false);
  };
  const [serviceType, setServiceType] = useState('maintenance');
  const [tankSize, setTankSize] = useState('medium');
  const [startDate, setStartDate] = useState('');
  const [visitInterval, setVisitInterval] = useState(30);
  const [notes, setNotes] = useState('');

  // Edit dialog
  const [editDialog, setEditDialog] = useState(false);
  const [editPlan, setEditPlan] = useState(null);
  const [editFields, setEditFields] = useState({});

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
        pending_visits: pendingVisits,
        service_type: serviceType,
        tank_size: tankSize,
        start_date: startDate,
        visit_interval_days: visitInterval,
        notes
      }, { headers: getAuthHeaders() });
      
      toast.success('AMC plan created!');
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
    setPendingVisits(12);
    setServiceType('maintenance');
    setTankSize('medium');
    setStartDate('');
    setVisitInterval(30);
    setNotes('');
  };

  const handleCompleteVisit = async (amcId) => {
    try {
      const res = await axios.post(`${API}/admin/amc/${amcId}/complete-visit`, {}, {
        headers: getAuthHeaders()
      });
      toast.success(`Visit completed! (${res.data.total_completed} total)`);
      fetchAmcPlans();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to complete visit');
    }
  };

  const openEditDialog = (plan) => {
    setEditPlan(plan);
    setEditFields({
      plan_name: plan.plan_name,
      total_visits: plan.total_visits,
      completed_visits: plan.completed_visits || 0,
      notes: plan.notes || '',
      status: plan.status
    });
    setEditDialog(true);
  };

  const handleEditSave = async () => {
    try {
      await axios.put(`${API}/admin/amc/${editPlan.id}`, editFields, {
        headers: getAuthHeaders()
      });
      toast.success('Plan updated!');
      setEditDialog(false);
      fetchAmcPlans();
    } catch (error) {
      toast.error('Failed to update plan');
    }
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
      setPendingVisits(preset.visits);
      setVisitInterval(preset.interval);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-4 py-3 flex items-center gap-3">
          <Button variant="ghost" size="icon" data-testid="back-btn" onClick={back}>
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-2 flex-1">
            <div className="w-9 h-9 bg-amber-500 rounded-xl flex items-center justify-center shadow-lg shadow-amber-500/30">
              <Star className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-lg font-bold text-slate-900">AMC Plans</h1>
          </div>
          <Button
            variant="outline"
            size="sm"
            data-testid="export-amc-btn"
            className="rounded-full"
            disabled={isExporting}
            onClick={exportPlans}
            title="Download all contracts as Excel"
          >
            <FileDown className="w-4 h-4 sm:mr-1" /><span className="hidden sm:inline">{isExporting ? 'Preparing…' : 'Export'}</span>
          </Button>
          <Button
            data-testid="create-amc-btn"
            onClick={() => setShowForm(!showForm)}
            size="sm"
            className="rounded-full bg-amber-500 hover:bg-amber-600 text-white"
          >
            <Plus className="w-4 h-4 mr-1" /> New Plan
          </Button>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-4 space-y-4">
        {/* Create Form */}
        {showForm && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white rounded-xl p-5 border border-slate-200 space-y-4"
          >
            <h2 className="font-heading text-base font-semibold text-slate-900">Create AMC Plan</h2>

            <div className="space-y-1.5">
              <Label className="text-sm">Customer Phone</Label>
              <Input
                data-testid="amc-customer-phone"
                placeholder="10-digit phone number"
                value={customerPhone}
                onChange={(e) => setCustomerPhone(e.target.value.replace(/\D/g, '').slice(0, 10))}
                maxLength={10}
              />
              <p className="text-xs text-slate-400">Works even if customer hasn't registered yet</p>
            </div>

            <div className="space-y-1.5">
              <Label className="text-sm">Plan Type</Label>
              <div className="flex flex-wrap gap-2">
                {planPresets.map((preset) => (
                  <button
                    key={preset.name}
                    data-testid={`plan-${preset.name}-btn`}
                    onClick={() => handlePresetSelect(preset)}
                    className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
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

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-sm">Total Visits Agreed</Label>
                <Input
                  data-testid="amc-total-visits"
                  type="number"
                  min="1"
                  max="52"
                  value={totalVisits}
                  onChange={(e) => { const value = parseInt(e.target.value) || 1; setTotalVisits(value); setPendingVisits(previous => Math.min(previous, value)); }}
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-sm">Pending Visits</Label>
                <Input
                  data-testid="amc-pending-visits"
                  type="number"
                  min="1"
                  max={totalVisits}
                  value={pendingVisits}
                  onChange={(e) => setPendingVisits(Math.min(parseInt(e.target.value) || 1, totalVisits))}
                />
                <p className="text-xs text-slate-400">Visits still to be served. {totalVisits - pendingVisits} counted as already done. Scheduling starts from the start date.</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-sm">Days Between Visits</Label>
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

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label className="text-sm">Service Type</Label>
                <Select value={serviceType} onValueChange={setServiceType}>
                  <SelectTrigger data-testid="amc-service-type"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="maintenance">Maintenance</SelectItem>
                    <SelectItem value="setup">Setup</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label className="text-sm">Tank Size</Label>
                <Select value={tankSize} onValueChange={setTankSize}>
                  <SelectTrigger data-testid="amc-tank-size"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="small">Small</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="large">Large</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="space-y-1.5">
              <Label className="text-sm">Start Date</Label>
              <Input
                data-testid="amc-start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                min={new Date().toISOString().split('T')[0]}
              />
            </div>

            <div className="space-y-1.5">
              <Label className="text-sm">Notes (Optional)</Label>
              <Textarea
                data-testid="amc-notes"
                placeholder="Special instructions..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="min-h-[60px]"
              />
            </div>

            <div className="flex gap-2 pt-2">
              <Button
                data-testid="submit-amc-btn"
                onClick={handleCreatePlan}
                disabled={isSubmitting}
                className="flex-1 bg-amber-500 hover:bg-amber-600 text-white rounded-full"
              >
                {isSubmitting ? 'Creating...' : 'Create AMC Plan'}
              </Button>
              <Button variant="outline" onClick={() => { setShowForm(false); resetForm(); }} className="rounded-full">
                Cancel
              </Button>
            </div>
          </motion.div>
        )}

        {/* Existing Plans */}
        {isLoading ? (
          <div className="text-center py-12 text-slate-500">Loading...</div>
        ) : amcPlans.length === 0 ? (
          <div className="text-center py-16">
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
              className="bg-white rounded-xl p-4 border border-slate-200"
            >
              <div className="flex flex-wrap items-start justify-between gap-2 mb-3">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="font-semibold text-slate-900 capitalize">{plan.plan_name} Plan</h3>
                    <Badge className={`capitalize text-xs ${
                      plan.status === 'active' ? 'bg-emerald-100 text-emerald-700' :
                      plan.status === 'completed' ? 'bg-sky-100 text-sky-700' :
                      'bg-red-100 text-red-700'
                    }`}>
                      {plan.status}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-1.5 text-sm text-slate-500">
                    <User className="w-3.5 h-3.5" />
                    <span>{plan.customer_name} ({plan.customer_phone})</span>
                  </div>
                </div>
                <div className="text-right text-xs text-slate-500">
                  <div className="flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>Start: {plan.start_date}</span>
                  </div>
                  <p className="capitalize">{plan.service_type} • {plan.tank_size}</p>
                </div>
              </div>

              {/* Progress */}
              <div className="grid grid-cols-3 gap-2 mb-3">
                <div className="bg-slate-50 rounded-lg p-2.5 text-center">
                  <p className="text-lg font-bold text-slate-900" data-testid={`amc-total-${plan.id}`}>{plan.total_visits}</p>
                  <p className="text-xs text-slate-500">Total agreed</p>
                </div>
                <div className="bg-emerald-50 rounded-lg p-2.5 text-center">
                  <p className="text-lg font-bold text-emerald-700" data-testid={`amc-done-${plan.id}`}>{plan.completed_visits || 0}</p>
                  <p className="text-xs text-slate-500">Completed</p>
                </div>
                <div className="bg-sky-50 rounded-lg p-2.5 text-center">
                  <p className="text-lg font-bold text-sky-700" data-testid={`amc-pending-${plan.id}`}>{plan.pending_visits ?? (plan.total_visits - (plan.completed_visits || 0))}</p>
                  <p className="text-xs text-slate-500">Pending</p>
                </div>
              </div>

              {/* Progress bar */}
              <div className="w-full bg-slate-100 rounded-full h-1.5 mb-3">
                <div
                  className="bg-emerald-500 h-1.5 rounded-full transition-all"
                  style={{ width: `${Math.min(((plan.completed_visits || 0) / plan.total_visits) * 100, 100)}%` }}
                />
              </div>

              {plan.notes && (
                <p className="text-xs text-slate-500 mb-3 italic">Note: {plan.notes}</p>
              )}

              {/* Actions */}
              <div className="flex gap-2 flex-wrap">
                {plan.status === 'active' && (
                  <Button
                    size="sm"
                    data-testid={`complete-visit-${plan.id}-btn`}
                    onClick={() => handleCompleteVisit(plan.id)}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white rounded-full text-xs"
                  >
                    <CheckCircle className="w-3.5 h-3.5 mr-1" /> Complete Visit
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="outline"
                  data-testid={`edit-amc-${plan.id}-btn`}
                  onClick={() => openEditDialog(plan)}
                  className="rounded-full text-xs"
                >
                  <Pencil className="w-3.5 h-3.5 mr-1" /> Edit
                </Button>
              </div>
            </motion.div>
          ))
        )}
      </div>

      {/* Edit Dialog */}
      <Dialog open={editDialog} onOpenChange={setEditDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Edit AMC Plan</DialogTitle>
            <DialogDescription>Update plan details</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-1.5">
              <Label className="text-sm">Plan Name</Label>
              <Input
                value={editFields.plan_name || ''}
                onChange={(e) => setEditFields({...editFields, plan_name: e.target.value})}
                data-testid="edit-plan-name"
              />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div className="space-y-1.5">
                <Label className="text-sm">Total Visits</Label>
                <Input
                  type="number"
                  min="1"
                  value={editFields.total_visits || 0}
                  onChange={(e) => setEditFields({...editFields, total_visits: parseInt(e.target.value) || 1})}
                  data-testid="edit-total-visits"
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-sm">Completed</Label>
                <Input
                  type="number"
                  min="0"
                  max={editFields.total_visits || 100}
                  value={editFields.completed_visits || 0}
                  onChange={(e) => setEditFields({...editFields, completed_visits: Math.min(parseInt(e.target.value) || 0, editFields.total_visits || 100)})}
                  data-testid="edit-completed-visits"
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-sm">Remaining</Label>
                <div className="h-10 flex items-center justify-center bg-slate-50 rounded-md border text-sm font-medium text-sky-700">
                  {(editFields.total_visits || 0) - (editFields.completed_visits || 0)}
                </div>
              </div>
            </div>
            <div className="space-y-1.5">
              <Label className="text-sm">Status</Label>
              <Select value={editFields.status || ''} onValueChange={(v) => setEditFields({...editFields, status: v})}>
                <SelectTrigger data-testid="edit-plan-status"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="cancelled">Cancelled</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="text-sm">Notes</Label>
              <Textarea
                value={editFields.notes || ''}
                onChange={(e) => setEditFields({...editFields, notes: e.target.value})}
                data-testid="edit-plan-notes"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialog(false)}>Cancel</Button>
            <Button onClick={handleEditSave} className="bg-amber-500 hover:bg-amber-600 text-white" data-testid="save-edit-btn">
              Save Changes
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminAmcPage;
