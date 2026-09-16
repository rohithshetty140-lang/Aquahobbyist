/**
 * StaffDashboardPage - Staff Member's Task Dashboard
 * 
 * Features:
 * 1. View assigned tasks
 * 2. Task detail view
 * 3. Update task status
 * 4. View own shop memberships
 */
import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import CommonHeader from '@/components/CommonHeader';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { toast } from 'sonner';
import { 
  ListTodo, 
  RefreshCcw,
  Phone,
  MapPin,
  Calendar,
  Clock,
  User,
  CheckCircle,
  XCircle,
  AlertCircle,
  Loader2,
  Eye,
  Play,
  Pause,
  ChevronRight,
  Building,
  Briefcase
} from 'lucide-react';
import axios from 'axios';
import { format } from 'date-fns';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const STATUS_CONFIG = {
  created: { color: 'bg-slate-100 text-slate-700', label: 'Created' },
  pending_assignment: { color: 'bg-amber-100 text-amber-800', label: 'Pending' },
  assigned: { color: 'bg-blue-100 text-blue-800', label: 'Assigned' },
  confirmed: { color: 'bg-indigo-100 text-indigo-800', label: 'Confirmed' },
  in_progress: { color: 'bg-purple-100 text-purple-800', label: 'In Progress' },
  waiting_customer: { color: 'bg-orange-100 text-orange-800', label: 'Waiting' },
  completed: { color: 'bg-emerald-100 text-emerald-800', label: 'Completed' },
  review_pending: { color: 'bg-teal-100 text-teal-800', label: 'Review' },
  closed: { color: 'bg-gray-100 text-gray-700', label: 'Closed' },
  cancelled: { color: 'bg-red-100 text-red-800', label: 'Cancelled' },
};

const PRIORITY_CONFIG = {
  low: { color: 'bg-slate-50 text-slate-600', label: 'Low' },
  normal: { color: 'bg-blue-50 text-blue-600', label: 'Normal' },
  high: { color: 'bg-orange-50 text-orange-600', label: 'High' },
  urgent: { color: 'bg-red-50 text-red-600', label: 'Urgent' },
};

// Staff can transition to these statuses
const STAFF_ALLOWED_STATUSES = [
  { value: 'confirmed', label: 'Confirm Assignment', from: ['assigned'] },
  { value: 'in_progress', label: 'Start Work', from: ['confirmed', 'waiting_customer'] },
  { value: 'waiting_customer', label: 'Waiting for Customer', from: ['in_progress'] },
  { value: 'completed', label: 'Mark Completed', from: ['in_progress', 'waiting_customer'] },
];

export default function StaffDashboardPage() {
  const navigate = useNavigate();
  const { token, user } = useAuth();
  const { currentShop } = useShop();
  
  const [activeTab, setActiveTab] = useState('tasks');
  const [tasks, setTasks] = useState([]);
  const [memberships, setMemberships] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  
  // Task Detail Dialog
  const [selectedTask, setSelectedTask] = useState(null);
  const [showTaskDialog, setShowTaskDialog] = useState(false);
  const [taskLoading, setTaskLoading] = useState(false);
  
  // Status Update Dialog
  const [showStatusDialog, setShowStatusDialog] = useState(false);
  const [newStatus, setNewStatus] = useState('');
  const [statusNotes, setStatusNotes] = useState('');
  const [statusLoading, setStatusLoading] = useState(false);

  const fetchTasks = useCallback(async () => {
    if (!currentShop?.id) return;
    
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (statusFilter) params.append('status', statusFilter);
      
      const res = await axios.get(`${API}/staff/my/tasks?${params.toString()}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setTasks(res.data.tasks || []);
    } catch (err) {
      console.error('Failed to fetch tasks:', err);
      if (err.response?.status === 403) {
        toast.error('You do not have active staff membership for this shop');
      } else {
        toast.error('Failed to load tasks');
      }
    } finally {
      setLoading(false);
    }
  }, [token, currentShop, statusFilter]);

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

  useEffect(() => {
    if (activeTab === 'tasks') {
      fetchTasks();
    } else {
      fetchMemberships();
    }
  }, [activeTab, fetchTasks, fetchMemberships]);

  const handleViewTask = async (task) => {
    setSelectedTask(task);
    setShowTaskDialog(true);
    setTaskLoading(true);
    
    try {
      const res = await axios.get(`${API}/staff/my/tasks/${task.id}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setSelectedTask(res.data);
    } catch (err) {
      console.error('Failed to fetch task detail:', err);
      toast.error('Failed to load task details');
    } finally {
      setTaskLoading(false);
    }
  };

  const handleStatusUpdateClick = (task) => {
    setSelectedTask(task);
    setNewStatus('');
    setStatusNotes('');
    setShowStatusDialog(true);
  };

  const getAvailableStatusTransitions = (currentStatus) => {
    return STAFF_ALLOWED_STATUSES.filter(s => s.from.includes(currentStatus));
  };

  const handleStatusUpdate = async () => {
    if (!newStatus || !selectedTask) {
      toast.error('Please select a status');
      return;
    }
    
    setStatusLoading(true);
    try {
      await axios.patch(`${API}/staff/my/tasks/${selectedTask.id}/status`, 
        { status: newStatus, notes: statusNotes },
        {
          headers: {
            Authorization: `Bearer ${token}`,
            'X-Shop-Id': currentShop.id
          }
        }
      );
      
      toast.success(`Task updated to ${STATUS_CONFIG[newStatus]?.label || newStatus}`);
      setShowStatusDialog(false);
      setShowTaskDialog(false);
      fetchTasks();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to update status');
    } finally {
      setStatusLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const config = STATUS_CONFIG[status] || { color: 'bg-gray-100 text-gray-700', label: status };
    return <Badge className={config.color}>{config.label}</Badge>;
  };

  const getPriorityBadge = (priority) => {
    const config = PRIORITY_CONFIG[priority] || PRIORITY_CONFIG.normal;
    return <Badge className={config.color}>{config.label}</Badge>;
  };

  if (!currentShop) {
    return (
      <div className="min-h-screen bg-slate-50">
        <CommonHeader />
        <div className="container mx-auto px-4 py-8 text-center">
          <AlertCircle className="w-12 h-12 mx-auto text-amber-500 mb-4" />
          <h2 className="text-xl font-semibold text-slate-700">No Shop Selected</h2>
          <p className="text-slate-500 mt-2">Please select a shop to view your tasks.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <CommonHeader />
      
      <main className="container mx-auto px-4 py-6" data-testid="staff-dashboard-page">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Briefcase className="w-7 h-7 text-blue-600" />
              My Dashboard
            </h1>
            <p className="text-slate-500 mt-1">
              {currentShop.name}
            </p>
          </div>
          
          <Button variant="outline" onClick={activeTab === 'tasks' ? fetchTasks : fetchMemberships}>
            <RefreshCcw className="w-4 h-4" />
          </Button>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
          <TabsList>
            <TabsTrigger value="tasks" className="flex items-center gap-2" data-testid="tasks-tab">
              <ListTodo className="w-4 h-4" />
              My Tasks
            </TabsTrigger>
            <TabsTrigger value="memberships" className="flex items-center gap-2" data-testid="memberships-tab">
              <Building className="w-4 h-4" />
              My Shops
            </TabsTrigger>
          </TabsList>

          {/* Tasks Tab */}
          <TabsContent value="tasks">
            {/* Status Filter */}
            <div className="flex gap-4 mb-4">
              <Select value={statusFilter || "all"} onValueChange={(val) => setStatusFilter(val === "all" ? "" : val)}>
                <SelectTrigger className="w-48" data-testid="task-status-filter">
                  <SelectValue placeholder="All Tasks" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Tasks</SelectItem>
                  <SelectItem value="assigned">Assigned</SelectItem>
                  <SelectItem value="confirmed">Confirmed</SelectItem>
                  <SelectItem value="in_progress">In Progress</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                </SelectContent>
              </Select>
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
                  <p className="text-slate-500 mt-2">
                    {statusFilter 
                      ? 'No tasks match the selected filter'
                      : 'You have no tasks assigned currently'}
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {tasks.map((task) => (
                  <Card 
                    key={task.id} 
                    className="hover:shadow-md transition-shadow cursor-pointer"
                    onClick={() => handleViewTask(task)}
                    data-testid={`task-card-${task.id}`}
                  >
                    <CardContent className="pt-4">
                      <div className="flex items-start justify-between">
                        <div>
                          <div className="flex items-center gap-2 mb-2">
                            <span className="font-mono text-sm text-blue-600 font-semibold">
                              {task.work_item_number}
                            </span>
                            {getStatusBadge(task.status)}
                            {getPriorityBadge(task.priority)}
                          </div>
                          
                          <h3 className="font-medium text-slate-900">
                            {task.customer_name || 'Customer'}
                          </h3>
                          
                          {task.customer_phone && (
                            <div className="flex items-center gap-1 text-sm text-slate-500 mt-1">
                              <Phone className="w-3 h-3" />
                              {task.customer_phone}
                            </div>
                          )}
                          
                          {task.customer_address && (
                            <div className="flex items-center gap-1 text-sm text-slate-500 mt-1">
                              <MapPin className="w-3 h-3" />
                              {task.customer_address}
                            </div>
                          )}
                        </div>
                        
                        <div className="text-right">
                          {task.schedule_date && (
                            <div className="flex items-center gap-1 text-sm text-slate-600">
                              <Calendar className="w-3 h-3" />
                              {format(new Date(task.schedule_date), 'MMM d')}
                            </div>
                          )}
                          {task.time_slot && (
                            <div className="flex items-center gap-1 text-sm text-slate-500">
                              <Clock className="w-3 h-3" />
                              {task.time_slot}
                            </div>
                          )}
                        </div>
                      </div>
                      
                      <div className="mt-4 flex justify-end">
                        <Button 
                          variant="outline" 
                          size="sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleStatusUpdateClick(task);
                          }}
                          disabled={getAvailableStatusTransitions(task.status).length === 0}
                          data-testid={`update-status-${task.id}`}
                        >
                          Update Status
                          <ChevronRight className="w-4 h-4 ml-1" />
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </TabsContent>

          {/* Memberships Tab */}
          <TabsContent value="memberships">
            {memberships.length === 0 ? (
              <Card>
                <CardContent className="py-12 text-center">
                  <Building className="w-12 h-12 mx-auto text-slate-300 mb-4" />
                  <h3 className="text-lg font-medium text-slate-700">No Shop Memberships</h3>
                  <p className="text-slate-500 mt-2">
                    You are not a staff member at any shop
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {memberships.map((membership) => (
                  <Card key={membership.id} data-testid={`membership-card-${membership.id}`}>
                    <CardContent className="pt-4">
                      <div className="flex items-start justify-between">
                        <div>
                          <h3 className="font-semibold text-lg">{membership.shop_name}</h3>
                          {membership.shop_address && (
                            <p className="text-sm text-slate-500 mt-1">
                              {membership.shop_address}, {membership.shop_city}
                            </p>
                          )}
                        </div>
                        <Badge className={
                          membership.status === 'active' 
                            ? 'bg-emerald-100 text-emerald-800' 
                            : 'bg-slate-100 text-slate-700'
                        }>
                          {membership.status}
                        </Badge>
                      </div>
                      
                      <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <span className="text-slate-500">Role:</span>
                          <span className="ml-2 font-medium capitalize">{membership.role}</span>
                        </div>
                        <div>
                          <span className="text-slate-500">Since:</span>
                          <span className="ml-2 font-medium">
                            {format(new Date(membership.created_at), 'MMM d, yyyy')}
                          </span>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </TabsContent>
        </Tabs>
      </main>

      {/* Task Detail Dialog */}
      <Dialog open={showTaskDialog} onOpenChange={setShowTaskDialog}>
        <DialogContent className="max-w-lg" data-testid="task-detail-dialog">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <span className="font-mono text-blue-600">{selectedTask?.work_item_number}</span>
              Task Details
            </DialogTitle>
          </DialogHeader>
          
          {taskLoading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
            </div>
          ) : selectedTask ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                {getStatusBadge(selectedTask.status)}
                {getPriorityBadge(selectedTask.priority)}
              </div>
              
              <div className="bg-slate-50 rounded-lg p-4">
                <h4 className="font-medium mb-2 flex items-center gap-2">
                  <User className="w-4 h-4" />
                  Customer
                </h4>
                <p className="font-semibold">{selectedTask.customer_name}</p>
                {selectedTask.customer_phone && (
                  <p className="text-sm text-slate-600 flex items-center gap-1 mt-1">
                    <Phone className="w-3 h-3" />
                    {selectedTask.customer_phone}
                  </p>
                )}
                {selectedTask.customer_address && (
                  <p className="text-sm text-slate-600 flex items-center gap-1 mt-1">
                    <MapPin className="w-3 h-3" />
                    {selectedTask.customer_address}
                    {selectedTask.customer_city && `, ${selectedTask.customer_city}`}
                  </p>
                )}
              </div>
              
              {selectedTask.tank && (
                <div className="bg-blue-50 rounded-lg p-4">
                  <h4 className="font-medium mb-2">Tank Details</h4>
                  <p className="font-semibold">{selectedTask.tank.name}</p>
                  <p className="text-sm text-slate-600">
                    {selectedTask.tank.size_liters}L - {selectedTask.tank.tank_type}
                  </p>
                </div>
              )}
              
              <div className="grid grid-cols-2 gap-4">
                {selectedTask.schedule_date && (
                  <div>
                    <span className="text-sm text-slate-500">Scheduled</span>
                    <p className="font-medium flex items-center gap-1">
                      <Calendar className="w-4 h-4" />
                      {format(new Date(selectedTask.schedule_date), 'MMM d, yyyy')}
                    </p>
                  </div>
                )}
                {selectedTask.time_slot && (
                  <div>
                    <span className="text-sm text-slate-500">Time</span>
                    <p className="font-medium flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      {selectedTask.time_slot}
                    </p>
                  </div>
                )}
              </div>
              
              {selectedTask.notes && (
                <div>
                  <span className="text-sm text-slate-500">Notes</span>
                  <p className="mt-1 text-sm bg-slate-50 p-2 rounded">{selectedTask.notes}</p>
                </div>
              )}
              
              <div className="flex gap-2 pt-4 border-t">
                <Button 
                  className="flex-1"
                  onClick={() => {
                    setShowTaskDialog(false);
                    handleStatusUpdateClick(selectedTask);
                  }}
                  disabled={getAvailableStatusTransitions(selectedTask.status).length === 0}
                >
                  Update Status
                </Button>
                <Button variant="outline" onClick={() => setShowTaskDialog(false)}>
                  Close
                </Button>
              </div>
            </div>
          ) : null}
        </DialogContent>
      </Dialog>

      {/* Status Update Dialog */}
      <Dialog open={showStatusDialog} onOpenChange={setShowStatusDialog}>
        <DialogContent data-testid="status-update-dialog">
          <DialogHeader>
            <DialogTitle>Update Task Status</DialogTitle>
            <DialogDescription>
              Task: {selectedTask?.work_item_number}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div>
              <Label>Current Status</Label>
              <div className="mt-1">
                {selectedTask && getStatusBadge(selectedTask.status)}
              </div>
            </div>
            
            <div>
              <Label>New Status</Label>
              <Select value={newStatus} onValueChange={setNewStatus}>
                <SelectTrigger data-testid="new-status-select">
                  <SelectValue placeholder="Select new status" />
                </SelectTrigger>
                <SelectContent>
                  {selectedTask && getAvailableStatusTransitions(selectedTask.status).map((s) => (
                    <SelectItem key={s.value} value={s.value}>
                      {s.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div>
              <Label>Notes (optional)</Label>
              <Textarea
                placeholder="Add notes about this status change..."
                value={statusNotes}
                onChange={(e) => setStatusNotes(e.target.value)}
                data-testid="status-notes-input"
              />
            </div>
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowStatusDialog(false)}>
              Cancel
            </Button>
            <Button 
              onClick={handleStatusUpdate}
              disabled={!newStatus || statusLoading}
              data-testid="confirm-status-update"
            >
              {statusLoading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
              Update Status
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
