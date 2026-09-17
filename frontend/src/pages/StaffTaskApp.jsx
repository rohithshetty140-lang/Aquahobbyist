/**
 * StaffTaskApp - Staff's Main Task Application
 * 
 * Master spec compliant:
 * - Bottom navigation: Home, Tasks, Profile
 * - Tasks list with: Due, Customer, Tank, Service/Order, Status, Action
 * - Task detail: Customer Name, Tank info, Notes
 * - Status workflow: Assigned → In Progress → Completed / Not Completed
 * - Not Completed requires reason
 */
import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { toast } from 'sonner';
import { 
  Home,
  ListTodo,
  User,
  Calendar,
  Clock,
  Phone,
  MapPin,
  Droplets,
  Fish,
  ChevronRight,
  ChevronDown,
  Play,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Loader2,
  FileText,
  MessageSquare,
  RefreshCcw,
  LogIn,
  LogOut,
  History,
  HelpCircle,
  Timer,
  Building
} from 'lucide-react';
import axios from 'axios';
import { format } from 'date-fns';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Status configuration per master spec
const STATUS_CONFIG = {
  assigned: { label: 'Assigned', color: 'bg-blue-100 text-blue-700', icon: AlertCircle },
  confirmed: { label: 'Confirmed', color: 'bg-sky-100 text-sky-700', icon: CheckCircle2 },
  in_progress: { label: 'In Progress', color: 'bg-purple-100 text-purple-700', icon: RefreshCcw },
  completed: { label: 'Completed', color: 'bg-emerald-100 text-emerald-700', icon: CheckCircle2 },
  not_completed: { label: 'Not Completed', color: 'bg-red-100 text-red-700', icon: XCircle },
  cancelled: { label: 'Cancelled', color: 'bg-gray-100 text-gray-700', icon: XCircle },
};

// Not Completed reasons per master spec
const NOT_COMPLETED_REASONS = [
  { value: 'customer_unavailable', label: 'Customer unavailable' },
  { value: 'customer_reschedule', label: 'Customer requested reschedule' },
  { value: 'material_unavailable', label: 'Required material/product unavailable' },
  { value: 'access_issue', label: 'Access/site issue' },
  { value: 'other', label: 'Other' },
];

// Bottom Nav Tab component
const BottomNav = ({ activeTab, onTabChange }) => (
  <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-slate-200 safe-area-inset-bottom z-50">
    <div className="flex justify-around items-center py-2 max-w-md mx-auto">
      <button
        onClick={() => onTabChange('home')}
        className={`flex flex-col items-center py-2 px-6 rounded-lg transition-colors ${
          activeTab === 'home' ? 'text-blue-600 bg-blue-50' : 'text-slate-500'
        }`}
        data-testid="nav-home"
      >
        <Home className="w-6 h-6" />
        <span className="text-xs mt-1 font-medium">Home</span>
      </button>
      
      <button
        onClick={() => onTabChange('tasks')}
        className={`flex flex-col items-center py-2 px-6 rounded-lg transition-colors ${
          activeTab === 'tasks' ? 'text-blue-600 bg-blue-50' : 'text-slate-500'
        }`}
        data-testid="nav-tasks"
      >
        <ListTodo className="w-6 h-6" />
        <span className="text-xs mt-1 font-medium">Tasks</span>
      </button>
      
      <button
        onClick={() => onTabChange('profile')}
        className={`flex flex-col items-center py-2 px-6 rounded-lg transition-colors ${
          activeTab === 'profile' ? 'text-blue-600 bg-blue-50' : 'text-slate-500'
        }`}
        data-testid="nav-profile"
      >
        <User className="w-6 h-6" />
        <span className="text-xs mt-1 font-medium">Profile</span>
      </button>
    </div>
  </div>
);

// Task Card for list view
const TaskCard = ({ task, onClick }) => {
  const statusConfig = STATUS_CONFIG[task.status] || STATUS_CONFIG.assigned;
  const StatusIcon = statusConfig.icon;
  
  return (
    <Card 
      className="mb-3 cursor-pointer hover:shadow-md transition-shadow"
      onClick={onClick}
      data-testid={`task-card-${task.id}`}
    >
      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            {/* Due Date & Status */}
            <div className="flex items-center gap-2 mb-2">
              <Badge className={statusConfig.color}>
                <StatusIcon className="w-3 h-3 mr-1" />
                {statusConfig.label}
              </Badge>
              {task.schedule_date && (
                <span className="text-xs text-slate-500 flex items-center gap-1">
                  <Calendar className="w-3 h-3" />
                  {format(new Date(task.schedule_date), 'MMM d')}
                </span>
              )}
              {task.time_slot && (
                <span className="text-xs text-slate-500 flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  {task.time_slot}
                </span>
              )}
            </div>
            
            {/* Customer */}
            <h3 className="font-semibold text-slate-900">{task.customer_name || 'Customer'}</h3>
            
            {/* Tank info if available */}
            {task.tank_name && (
              <div className="text-sm text-slate-600 mt-1 flex items-center gap-1">
                <Fish className="w-3 h-3" />
                {task.tank_name}
                {task.tank_size && <span className="text-slate-400">({task.tank_size}L)</span>}
              </div>
            )}
            
            {/* Service/Order type */}
            <div className="text-xs text-slate-500 mt-1">
              {task.booking_ids?.length > 0 && <span>Service</span>}
              {task.order_ids?.length > 0 && <span>Delivery</span>}
              {task.amc_visit_ids?.length > 0 && <span>AMC Visit</span>}
            </div>
          </div>
          
          <ChevronRight className="w-5 h-5 text-slate-400" />
        </div>
      </CardContent>
    </Card>
  );
};

// Task Detail Dialog
const TaskDetailDialog = ({ task, isOpen, onClose, onStatusUpdate, token, shopId }) => {
  const [loading, setLoading] = useState(false);
  const [showNotCompletedForm, setShowNotCompletedForm] = useState(false);
  const [notCompletedReason, setNotCompletedReason] = useState('');
  const [otherExplanation, setOtherExplanation] = useState('');
  const [updating, setUpdating] = useState(false);
  
  if (!task) return null;
  
  const statusConfig = STATUS_CONFIG[task.status] || STATUS_CONFIG.assigned;
  const StatusIcon = statusConfig.icon;
  
  // Determine available actions based on current status (per master spec)
  const getAvailableActions = () => {
    switch (task.status) {
      case 'assigned':
        return [
          { status: 'in_progress', label: 'Start Work', icon: Play, color: 'bg-purple-600 hover:bg-purple-700' }
        ];
      case 'confirmed':
        return [
          { status: 'in_progress', label: 'Start Work', icon: Play, color: 'bg-purple-600 hover:bg-purple-700' }
        ];
      case 'in_progress':
        return [
          { status: 'completed', label: 'Mark Completed', icon: CheckCircle2, color: 'bg-emerald-600 hover:bg-emerald-700' },
          { status: 'not_completed', label: 'Not Completed', icon: XCircle, color: 'bg-red-600 hover:bg-red-700', special: true }
        ];
      default:
        return [];
    }
  };
  
  const handleStatusChange = async (newStatus) => {
    if (newStatus === 'not_completed') {
      setShowNotCompletedForm(true);
      return;
    }
    
    setUpdating(true);
    try {
      await axios.patch(
        `${API}/staff/my/tasks/${task.id}/status`,
        { status: newStatus },
        {
          headers: {
            Authorization: `Bearer ${token}`,
            'X-Shop-Id': shopId
          }
        }
      );
      toast.success(`Task ${newStatus === 'completed' ? 'completed' : 'updated'}`);
      onStatusUpdate();
      onClose();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to update status');
    } finally {
      setUpdating(false);
    }
  };
  
  const handleNotCompletedSubmit = async () => {
    if (!notCompletedReason) {
      toast.error('Please select a reason');
      return;
    }
    if (notCompletedReason === 'other' && !otherExplanation.trim()) {
      toast.error('Please provide an explanation');
      return;
    }
    
    setUpdating(true);
    try {
      const reasonText = notCompletedReason === 'other' 
        ? `Other: ${otherExplanation}` 
        : NOT_COMPLETED_REASONS.find(r => r.value === notCompletedReason)?.label;
      
      await axios.patch(
        `${API}/staff/my/tasks/${task.id}/status`,
        { 
          status: 'not_completed',
          completion_reason: reasonText,
          notes: `Not completed: ${reasonText}`
        },
        {
          headers: {
            Authorization: `Bearer ${token}`,
            'X-Shop-Id': shopId
          }
        }
      );
      toast.success('Task marked as not completed');
      setShowNotCompletedForm(false);
      onStatusUpdate();
      onClose();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to update status');
    } finally {
      setUpdating(false);
    }
  };
  
  const actions = getAvailableActions();
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-md max-h-[90vh] overflow-y-auto" data-testid="task-detail-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Badge className={statusConfig.color}>
              <StatusIcon className="w-3 h-3 mr-1" />
              {statusConfig.label}
            </Badge>
            <span className="font-mono text-sm text-slate-500">{task.work_item_number}</span>
          </DialogTitle>
        </DialogHeader>
        
        {showNotCompletedForm ? (
          <div className="space-y-4 py-4">
            <div>
              <Label className="text-base font-medium">Why couldn't this task be completed?</Label>
              <Select value={notCompletedReason} onValueChange={setNotCompletedReason}>
                <SelectTrigger className="mt-2" data-testid="not-completed-reason">
                  <SelectValue placeholder="Select a reason" />
                </SelectTrigger>
                <SelectContent>
                  {NOT_COMPLETED_REASONS.map((reason) => (
                    <SelectItem key={reason.value} value={reason.value}>
                      {reason.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            {notCompletedReason === 'other' && (
              <div>
                <Label>Please explain</Label>
                <Textarea
                  placeholder="Provide details..."
                  value={otherExplanation}
                  onChange={(e) => setOtherExplanation(e.target.value)}
                  className="mt-2"
                  data-testid="other-explanation"
                />
              </div>
            )}
            
            <div className="flex gap-2 pt-4">
              <Button variant="outline" onClick={() => setShowNotCompletedForm(false)} className="flex-1">
                Back
              </Button>
              <Button 
                onClick={handleNotCompletedSubmit}
                disabled={updating}
                className="flex-1 bg-red-600 hover:bg-red-700"
                data-testid="submit-not-completed"
              >
                {updating ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
                Submit
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Customer Info */}
            <div className="bg-slate-50 rounded-lg p-4">
              <h4 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
                <User className="w-4 h-4" />
                Customer
              </h4>
              <p className="font-medium">{task.customer_name}</p>
              {task.customer_phone && (
                <a 
                  href={`tel:${task.customer_phone}`}
                  className="text-sm text-blue-600 flex items-center gap-1 mt-1"
                >
                  <Phone className="w-3 h-3" />
                  {task.customer_phone}
                </a>
              )}
              {task.customer_address && (
                <p className="text-sm text-slate-500 flex items-center gap-1 mt-1">
                  <MapPin className="w-3 h-3" />
                  {task.customer_address}
                </p>
              )}
            </div>
            
            {/* Tank Info - per master spec */}
            {task.tank && (
              <div className="bg-blue-50 rounded-lg p-4">
                <h4 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
                  <Droplets className="w-4 h-4 text-blue-600" />
                  Tank
                </h4>
                
                {/* Tank Photo */}
                {task.tank.photo_url && (
                  <img 
                    src={task.tank.photo_url} 
                    alt={task.tank.name}
                    className="w-full h-32 object-cover rounded-lg mb-3"
                  />
                )}
                
                {/* Tank Name */}
                <p className="font-medium">{task.tank.name}</p>
                
                {/* Size */}
                {task.tank.size_liters && (
                  <p className="text-sm text-slate-600">{task.tank.size_liters}L</p>
                )}
                
                {/* Type */}
                {task.tank.tank_type && (
                  <p className="text-sm text-slate-600 capitalize">{task.tank.tank_type}</p>
                )}
                
                {/* Livestock */}
                {task.tank.livestock && (
                  <div className="flex items-center gap-1 text-sm text-slate-600 mt-1">
                    <Fish className="w-3 h-3" />
                    {task.tank.livestock}
                  </div>
                )}
              </div>
            )}
            
            {/* Customer Note */}
            {task.notes && (
              <div className="bg-amber-50 rounded-lg p-4">
                <h4 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
                  <MessageSquare className="w-4 h-4 text-amber-600" />
                  Customer Note
                </h4>
                <p className="text-sm text-slate-700">{task.notes}</p>
              </div>
            )}
            
            {/* Shop Note */}
            {task.shop_notes && (
              <div className="bg-purple-50 rounded-lg p-4">
                <h4 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-purple-600" />
                  Shop Note
                </h4>
                <p className="text-sm text-slate-700">{task.shop_notes}</p>
              </div>
            )}
            
            {/* Schedule */}
            <div className="flex items-center gap-4 text-sm text-slate-600">
              {task.schedule_date && (
                <div className="flex items-center gap-1">
                  <Calendar className="w-4 h-4" />
                  {format(new Date(task.schedule_date), 'EEEE, MMM d, yyyy')}
                </div>
              )}
              {task.time_slot && (
                <div className="flex items-center gap-1">
                  <Clock className="w-4 h-4" />
                  {task.time_slot}
                </div>
              )}
            </div>
            
            {/* Action Buttons */}
            {actions.length > 0 && (
              <div className="flex flex-col gap-2 pt-4 border-t">
                {actions.map((action) => (
                  <Button
                    key={action.status}
                    onClick={() => handleStatusChange(action.status)}
                    disabled={updating}
                    className={`w-full ${action.color}`}
                    data-testid={`action-${action.status}`}
                  >
                    {updating ? (
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    ) : (
                      <action.icon className="w-4 h-4 mr-2" />
                    )}
                    {action.label}
                  </Button>
                ))}
              </div>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

// Home Tab Content
const HomeTab = ({ user, stats, onViewAllTasks }) => (
  <div className="space-y-6 pb-24">
    {/* Welcome Card */}
    <div className="bg-gradient-to-r from-blue-600 to-blue-700 rounded-2xl p-6 text-white">
      <h2 className="text-xl font-bold">Welcome, {user?.name?.split(' ')[0]}!</h2>
      <p className="text-blue-100 mt-1">You have {stats.pending} pending tasks</p>
      
      <div className="flex gap-4 mt-4">
        <div className="bg-white/20 rounded-lg px-4 py-2">
          <p className="text-2xl font-bold">{stats.pending}</p>
          <p className="text-xs text-blue-100">Pending</p>
        </div>
        <div className="bg-white/20 rounded-lg px-4 py-2">
          <p className="text-2xl font-bold">{stats.inProgress}</p>
          <p className="text-xs text-blue-100">In Progress</p>
        </div>
        <div className="bg-white/20 rounded-lg px-4 py-2">
          <p className="text-2xl font-bold">{stats.completed}</p>
          <p className="text-xs text-blue-100">Completed</p>
        </div>
      </div>
    </div>
    
    {/* Quick Action */}
    <Button 
      onClick={onViewAllTasks}
      className="w-full bg-slate-900 hover:bg-slate-800"
      data-testid="view-all-tasks-btn"
    >
      <ListTodo className="w-4 h-4 mr-2" />
      View All Tasks
    </Button>
  </div>
);

// Tasks Tab Content
const TasksTab = ({ tasks, loading, onTaskClick, onRefresh }) => (
  <div className="pb-24">
    <div className="flex items-center justify-between mb-4">
      <h2 className="text-lg font-semibold text-slate-900">My Tasks</h2>
      <Button variant="ghost" size="sm" onClick={onRefresh}>
        <RefreshCcw className="w-4 h-4" />
      </Button>
    </div>
    
    {loading ? (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    ) : tasks.length === 0 ? (
      <Card>
        <CardContent className="py-12 text-center">
          <ListTodo className="w-12 h-12 mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-medium text-slate-700">No Tasks Assigned</h3>
          <p className="text-slate-500 mt-2">You have no tasks at the moment</p>
        </CardContent>
      </Card>
    ) : (
      <div>
        {tasks.map((task) => (
          <TaskCard 
            key={task.id} 
            task={task} 
            onClick={() => onTaskClick(task)} 
          />
        ))}
      </div>
    )}
  </div>
);

// Profile Tab Content - Enhanced with Attendance
const ProfileTab = ({ user, memberships, currentShop, token, onLogout }) => {
  const [todayAttendance, setTodayAttendance] = useState(null);
  const [attendanceHistory, setAttendanceHistory] = useState([]);
  const [loadingAttendance, setLoadingAttendance] = useState(true);
  const [checkingIn, setCheckingIn] = useState(false);
  const [checkingOut, setCheckingOut] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [expandedDays, setExpandedDays] = useState({});
  const [elapsedMinutes, setElapsedMinutes] = useState(0);
  
  // Fetch today's attendance
  const fetchTodayAttendance = useCallback(async () => {
    if (!currentShop?.id) return;
    
    setLoadingAttendance(true);
    try {
      const res = await axios.get(`${API}/attendance/my/today`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setTodayAttendance(res.data);
    } catch (err) {
      // No attendance record for today is normal
      if (err.response?.status !== 404) {
        console.error('Failed to fetch attendance:', err);
      }
      setTodayAttendance(null);
    } finally {
      setLoadingAttendance(false);
    }
  }, [token, currentShop]);
  
  // Fetch attendance history
  const fetchAttendanceHistory = async () => {
    if (!currentShop?.id) return;
    
    setLoadingHistory(true);
    try {
      const res = await axios.get(`${API}/attendance/my/history?page_size=7`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setAttendanceHistory(res.data.records || []);
    } catch (err) {
      console.error('Failed to fetch attendance history:', err);
    } finally {
      setLoadingHistory(false);
    }
  };
  
  useEffect(() => {
    fetchTodayAttendance();
  }, [fetchTodayAttendance]);
  
  // Calculate elapsed time when currently checked in
  useEffect(() => {
    if (!todayAttendance?.currently_checked_in || !todayAttendance?.check_events?.length) {
      setElapsedMinutes(0);
      return;
    }
    
    // Calculate total worked time from all IN→OUT pairs + current active session
    const calculateElapsed = () => {
      const events = [...todayAttendance.check_events].sort((a, b) => 
        new Date(a.time) - new Date(b.time)
      );
      
      let totalMinutes = todayAttendance.total_minutes || 0;
      
      // If currently checked in, add time since last check-in
      if (todayAttendance.currently_checked_in && events.length > 0) {
        const lastEvent = events[events.length - 1];
        if (lastEvent.type === 'in') {
          const lastCheckIn = new Date(lastEvent.time);
          const now = new Date();
          const currentSessionMinutes = Math.floor((now - lastCheckIn) / 60000);
          totalMinutes += currentSessionMinutes;
        }
      }
      
      setElapsedMinutes(totalMinutes);
    };
    
    calculateElapsed();
    // Update every minute when checked in
    const interval = setInterval(calculateElapsed, 60000);
    return () => clearInterval(interval);
  }, [todayAttendance]);
  
  // Handle Check In
  const handleCheckIn = async () => {
    setCheckingIn(true);
    try {
      await axios.post(`${API}/attendance/check-in`, {}, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      toast.success('Checked in successfully!');
      fetchTodayAttendance();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to check in');
    } finally {
      setCheckingIn(false);
    }
  };
  
  // Handle Check Out
  const handleCheckOut = async () => {
    setCheckingOut(true);
    try {
      await axios.post(`${API}/attendance/check-out`, {}, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      toast.success('Checked out successfully!');
      fetchTodayAttendance();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to check out');
    } finally {
      setCheckingOut(false);
    }
  };
  
  // Toggle history view
  const toggleHistory = () => {
    if (!showHistory) {
      fetchAttendanceHistory();
    }
    setShowHistory(!showHistory);
  };
  
  // Toggle day expansion in history
  const toggleDayExpansion = (recordId) => {
    setExpandedDays(prev => ({
      ...prev,
      [recordId]: !prev[recordId]
    }));
  };
  
  // Format UTC time to shop timezone display
  const formatTimeInShopTz = (isoString, shopTimezone) => {
    if (!isoString) return '--:--';
    try {
      const date = new Date(isoString);
      // Format in shop timezone
      return date.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: true,
        timeZone: shopTimezone || 'Asia/Kolkata'
      });
    } catch (e) {
      return '--:--';
    }
  };
  
  // Format minutes to hours and minutes
  const formatMinutes = (minutes) => {
    if (minutes === null || minutes === undefined || minutes < 0) return '0h 0m';
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return `${hours}h ${mins}m`;
  };
  
  // Get shop timezone from attendance data or default
  const shopTimezone = todayAttendance?.shop_timezone || 'Asia/Kolkata';
  
  // Determine display values
  const getDisplayValues = () => {
    if (!todayAttendance || !todayAttendance.has_attendance) {
      // Before any check-in
      return {
        checkInTime: '--:--',
        checkOutTime: '--:--',
        workingHours: '0h 0m',
        showCheckIn: true
      };
    }
    
    const checkInTime = formatTimeInShopTz(todayAttendance.first_check_in, shopTimezone);
    
    // Only show check-out time if actually checked out (last_check_out exists)
    const checkOutTime = todayAttendance.last_check_out && !todayAttendance.currently_checked_in
      ? formatTimeInShopTz(todayAttendance.last_check_out, shopTimezone)
      : '--:--';
    
    // Working hours: use elapsed minutes if checked in, otherwise total_minutes
    const workingHours = todayAttendance.currently_checked_in
      ? formatMinutes(elapsedMinutes)
      : formatMinutes(todayAttendance.total_minutes || 0);
    
    return {
      checkInTime,
      checkOutTime,
      workingHours,
      showCheckIn: !todayAttendance.currently_checked_in
    };
  };
  
  const displayValues = getDisplayValues();
  
  return (
    <div className="pb-24 space-y-4">
      {/* Profile Card */}
      <Card data-testid="profile-card">
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center">
              <span className="text-2xl font-bold text-blue-700">
                {user?.name?.charAt(0)?.toUpperCase() || '?'}
              </span>
            </div>
            <div>
              <h2 className="text-xl font-semibold" data-testid="profile-name">{user?.name}</h2>
              <p className="text-slate-500">{user?.phone}</p>
            </div>
          </div>
        </CardContent>
      </Card>
      
      {/* Assigned Shop */}
      {currentShop && (
        <Card data-testid="assigned-shop-card">
          <CardContent className="py-4">
            <div className="flex items-center gap-3">
              <Building className="w-5 h-5 text-blue-600" />
              <div>
                <p className="text-sm text-slate-500">Assigned Shop</p>
                <p className="font-semibold">{currentShop.name}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
      
      {/* Attendance Section */}
      <Card data-testid="attendance-card">
        <CardHeader className="pb-2">
          <CardTitle className="text-base flex items-center gap-2">
            <Timer className="w-5 h-5 text-emerald-600" />
            Today's Attendance
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loadingAttendance ? (
            <div className="flex justify-center py-4">
              <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
            </div>
          ) : (
            <div className="space-y-4">
              {/* Attendance Status */}
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="bg-slate-50 rounded-lg p-3">
                  <LogIn className="w-5 h-5 mx-auto text-emerald-600 mb-1" />
                  <p className="text-xs text-slate-500">Check In</p>
                  <p className="font-semibold text-sm" data-testid="first-checkin-time">
                    {displayValues.checkInTime}
                  </p>
                </div>
                <div className="bg-slate-50 rounded-lg p-3">
                  <LogOut className="w-5 h-5 mx-auto text-red-500 mb-1" />
                  <p className="text-xs text-slate-500">Check Out</p>
                  <p className="font-semibold text-sm" data-testid="last-checkout-time">
                    {displayValues.checkOutTime}
                  </p>
                </div>
                <div className="bg-slate-50 rounded-lg p-3">
                  <Clock className="w-5 h-5 mx-auto text-blue-600 mb-1" />
                  <p className="text-xs text-slate-500">Working</p>
                  <p className="font-semibold text-sm" data-testid="working-hours">
                    {displayValues.workingHours}
                  </p>
                </div>
              </div>
              
              {/* Check In / Check Out Buttons */}
              <div className="flex gap-2">
                {displayValues.showCheckIn ? (
                  <Button 
                    className="flex-1 bg-emerald-600 hover:bg-emerald-700"
                    onClick={handleCheckIn}
                    disabled={checkingIn}
                    data-testid="check-in-btn"
                  >
                    {checkingIn ? (
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    ) : (
                      <LogIn className="w-4 h-4 mr-2" />
                    )}
                    Check In
                  </Button>
                ) : (
                  <Button 
                    className="flex-1 bg-red-500 hover:bg-red-600"
                    onClick={handleCheckOut}
                    disabled={checkingOut}
                    data-testid="check-out-btn"
                  >
                    {checkingOut ? (
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    ) : (
                      <LogOut className="w-4 h-4 mr-2" />
                    )}
                    Check Out
                  </Button>
                )}
              </div>
              
              {/* Current Status Badge */}
              {todayAttendance?.has_attendance && (
                <div className="text-center">
                  <Badge className={todayAttendance.currently_checked_in 
                    ? 'bg-emerald-100 text-emerald-700' 
                    : 'bg-slate-100 text-slate-700'
                  } data-testid="attendance-status-badge">
                    {todayAttendance.currently_checked_in ? 'Currently Working' : 'Checked Out'}
                  </Badge>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
      
      {/* Attendance History */}
      <Card data-testid="attendance-history-card">
        <CardHeader className="pb-2">
          <button 
            className="w-full flex items-center justify-between"
            onClick={toggleHistory}
            data-testid="toggle-history-btn"
          >
            <CardTitle className="text-base flex items-center gap-2">
              <History className="w-5 h-5 text-purple-600" />
              Attendance History
            </CardTitle>
            <ChevronDown className={`w-5 h-5 text-slate-400 transition-transform ${showHistory ? 'rotate-180' : ''}`} />
          </button>
        </CardHeader>
        
        {showHistory && (
          <CardContent>
            {loadingHistory ? (
              <div className="flex justify-center py-4">
                <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
              </div>
            ) : attendanceHistory.length === 0 ? (
              <p className="text-center text-slate-500 py-4">No attendance records yet</p>
            ) : (
              <div className="space-y-2">
                {attendanceHistory.map((record) => {
                  const recordTz = record.shop_timezone || shopTimezone;
                  const hasMultipleEvents = record.check_events && record.check_events.length > 2;
                  const isExpanded = expandedDays[record.id];
                  
                  return (
                    <div 
                      key={record.id} 
                      className="border rounded-lg overflow-hidden"
                      data-testid={`history-record-${record.id}`}
                    >
                      {/* Summary row */}
                      <button
                        className="w-full flex items-center justify-between p-3 hover:bg-slate-50"
                        onClick={() => hasMultipleEvents && toggleDayExpansion(record.id)}
                      >
                        <div className="text-left">
                          <p className="font-medium text-sm">{record.date}</p>
                          <p className="text-xs text-slate-500">
                            {formatTimeInShopTz(record.first_check_in, recordTz)} — {formatTimeInShopTz(record.last_check_out, recordTz)}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className="text-xs">
                            {formatMinutes(record.total_minutes)}
                          </Badge>
                          {hasMultipleEvents && (
                            <ChevronDown className={`w-4 h-4 text-slate-400 transition-transform ${isExpanded ? 'rotate-180' : ''}`} />
                          )}
                        </div>
                      </button>
                      
                      {/* Expanded events */}
                      {isExpanded && hasMultipleEvents && (
                        <div className="border-t bg-slate-50 p-3 space-y-1">
                          {[...record.check_events]
                            .sort((a, b) => new Date(a.time) - new Date(b.time))
                            .map((event, idx) => (
                            <div key={idx} className="flex items-center gap-2 text-xs">
                              {event.type === 'in' ? (
                                <LogIn className="w-3 h-3 text-emerald-600" />
                              ) : (
                                <LogOut className="w-3 h-3 text-red-500" />
                              )}
                              <span className="text-slate-600">
                                {formatTimeInShopTz(event.time, recordTz)}
                              </span>
                              <span className="text-slate-400">
                                — {event.type === 'in' ? 'Check In' : 'Check Out'}
                                {event.auto && ' (Auto)'}
                              </span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        )}
      </Card>
      
      {/* Shop Memberships */}
      {memberships.length > 0 && (
        <Card data-testid="memberships-card">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">My Shops</CardTitle>
          </CardHeader>
          <CardContent>
            {memberships.map((m) => (
              <div key={m.id} className="flex items-center justify-between py-2 border-b last:border-0">
                <div>
                  <p className="font-medium">{m.shop_name}</p>
                  <p className="text-xs text-slate-500 capitalize">{m.role}</p>
                </div>
                <Badge className={m.status === 'active' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100'}>
                  {m.status}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
      
      {/* Help */}
      <Card className="cursor-pointer hover:bg-slate-50" data-testid="help-card">
        <CardContent className="py-4">
          <div className="flex items-center gap-3">
            <HelpCircle className="w-5 h-5 text-blue-600" />
            <span className="font-medium">Help & Support</span>
            <ChevronRight className="w-5 h-5 text-slate-400 ml-auto" />
          </div>
        </CardContent>
      </Card>
      
      {/* Logout */}
      <Button 
        variant="outline" 
        className="w-full text-red-600 border-red-200 hover:bg-red-50"
        onClick={onLogout}
        data-testid="logout-btn"
      >
        <LogOut className="w-4 h-4 mr-2" />
        Logout
      </Button>
    </div>
  );
};

// Main StaffTaskApp Component
export default function StaffTaskApp() {
  const navigate = useNavigate();
  const { token, user, logout } = useAuth();
  const { currentShop } = useShop();
  
  const [activeTab, setActiveTab] = useState('home');
  const [tasks, setTasks] = useState([]);
  const [memberships, setMemberships] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({ pending: 0, inProgress: 0, completed: 0 });
  
  // Task Detail Dialog
  const [selectedTask, setSelectedTask] = useState(null);
  const [showTaskDetail, setShowTaskDetail] = useState(false);

  const fetchTasks = useCallback(async () => {
    if (!currentShop?.id) return;
    
    setLoading(true);
    try {
      const res = await axios.get(`${API}/staff/my/tasks`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      
      const taskList = res.data.tasks || [];
      setTasks(taskList);
      
      // Calculate stats
      setStats({
        pending: taskList.filter(t => ['assigned', 'confirmed'].includes(t.status)).length,
        inProgress: taskList.filter(t => t.status === 'in_progress').length,
        completed: taskList.filter(t => t.status === 'completed').length
      });
    } catch (err) {
      if (err.response?.status !== 403) {
        console.error('Failed to fetch tasks:', err);
      }
    } finally {
      setLoading(false);
    }
  }, [token, currentShop]);

  const fetchMemberships = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/staff/my/membership`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setMemberships(res.data.memberships || []);
    } catch (err) {
      console.error('Failed to fetch memberships:', err);
    }
  }, [token]);

  const fetchTaskDetail = async (task) => {
    try {
      const res = await axios.get(`${API}/staff/my/tasks/${task.id}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setSelectedTask(res.data);
    } catch (err) {
      setSelectedTask(task); // Fallback to basic info
    }
    setShowTaskDetail(true);
  };

  useEffect(() => {
    fetchTasks();
    fetchMemberships();
  }, [fetchTasks, fetchMemberships]);

  const handleTaskClick = (task) => {
    fetchTaskDetail(task);
  };

  const handleStatusUpdate = () => {
    fetchTasks();
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (!currentShop) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-4">
        <AlertCircle className="w-12 h-12 text-amber-500 mb-4" />
        <h2 className="text-xl font-semibold text-slate-700">No Shop Selected</h2>
        <p className="text-slate-500 mt-2 text-center">Please select a shop to view your tasks.</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50" data-testid="staff-task-app">
      {/* Header */}
      <div className="bg-white border-b border-slate-200 p-4 sticky top-0 z-40">
        <h1 className="font-bold text-slate-900">{currentShop.name}</h1>
        <p className="text-xs text-slate-500">Staff Dashboard</p>
      </div>
      
      {/* Main Content */}
      <main className="p-4 max-w-md mx-auto">
        {activeTab === 'home' && (
          <HomeTab 
            user={user} 
            stats={stats} 
            onViewAllTasks={() => setActiveTab('tasks')} 
          />
        )}
        
        {activeTab === 'tasks' && (
          <TasksTab 
            tasks={tasks} 
            loading={loading} 
            onTaskClick={handleTaskClick}
            onRefresh={fetchTasks}
          />
        )}
        
        {activeTab === 'profile' && (
          <ProfileTab 
            user={user} 
            memberships={memberships}
            currentShop={currentShop}
            token={token}
            onLogout={handleLogout}
          />
        )}
      </main>
      
      {/* Bottom Navigation */}
      <BottomNav activeTab={activeTab} onTabChange={setActiveTab} />
      
      {/* Task Detail Dialog */}
      <TaskDetailDialog
        task={selectedTask}
        isOpen={showTaskDetail}
        onClose={() => setShowTaskDetail(false)}
        onStatusUpdate={handleStatusUpdate}
        token={token}
        shopId={currentShop?.id}
      />
    </div>
  );
}
