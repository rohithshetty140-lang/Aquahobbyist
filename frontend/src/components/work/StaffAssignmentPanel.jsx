/**
 * StaffAssignmentPanel - Panel for assigning/managing staff on work items
 * 
 * Features:
 * - Smart recommendations with scores
 * - Multi-staff assignment
 * - Role selection (service, delivery, helper, supervisor)
 * - Availability status display
 * - Remove/Replace staff
 */
import { useState, useEffect } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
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
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { toast } from 'sonner';
import {
  User,
  UserPlus,
  UserMinus,
  Phone,
  Star,
  CheckCircle2,
  Clock,
  AlertCircle,
  Loader2,
  Sparkles,
  MapPin,
  History,
  Briefcase
} from 'lucide-react';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const STAFF_ROLES = [
  { value: 'service', label: 'Service Technician', color: 'bg-purple-100 text-purple-700' },
  { value: 'delivery', label: 'Delivery Executive', color: 'bg-emerald-100 text-emerald-700' },
  { value: 'helper', label: 'Helper', color: 'bg-amber-100 text-amber-700' },
  { value: 'supervisor', label: 'Supervisor', color: 'bg-slate-100 text-slate-700' },
  { value: 'both', label: 'Service + Delivery', color: 'bg-blue-100 text-blue-700' },
];

const STATUS_COLORS = {
  free: 'bg-emerald-500',
  busy: 'bg-amber-500',
  fully_occupied: 'bg-red-500',
  on_leave: 'bg-slate-400',
  offline: 'bg-slate-300',
};

const STATUS_LABELS = {
  free: '🟢 Available',
  busy: '🟡 Busy',
  fully_occupied: '🔴 Fully Occupied',
  on_leave: '⚪ On Leave',
  offline: '⚫ Offline',
};

export const StaffAssignmentPanel = ({
  isOpen,
  onClose,
  workItem,
  getAuthHeaders,
  onAssignmentComplete,
}) => {
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [allStaff, setAllStaff] = useState([]);
  const [selectedStaff, setSelectedStaff] = useState(null);
  const [selectedRole, setSelectedRole] = useState('service');
  const [assigning, setAssigning] = useState(false);
  const [removing, setRemoving] = useState(null);
  
  useEffect(() => {
    if (isOpen && workItem) {
      fetchStaffData();
    }
  }, [isOpen, workItem]);
  
  const fetchStaffData = async () => {
    setLoading(true);
    try {
      const [recsRes, staffRes] = await Promise.all([
        axios.get(`${API}/work-items/${workItem.id}/staff-recommendations`, {
          headers: getAuthHeaders()
        }),
        axios.get(`${API}/staff/availability?date=${workItem.schedule_date || new Date().toISOString().split('T')[0]}`, {
          headers: getAuthHeaders()
        })
      ]);
      
      setRecommendations(recsRes.data.recommendations || []);
      setAllStaff(staffRes.data.staff || []);
    } catch (error) {
      console.error('Error fetching staff data:', error);
      toast.error('Failed to load staff data');
    }
    setLoading(false);
  };
  
  const handleAssign = async (staffId, role) => {
    setAssigning(true);
    try {
      await axios.post(
        `${API}/work-items/${workItem.id}/assign`,
        { staff_id: staffId, role, version: workItem.version },
        { headers: getAuthHeaders() }
      );
      
      toast.success('Staff assigned successfully');
      onAssignmentComplete?.();
      onClose();
    } catch (error) {
      if (error.response?.status === 409) {
        toast.error('Work item was modified. Please refresh and try again.');
      } else {
        toast.error(error.response?.data?.detail || 'Failed to assign staff');
      }
    }
    setAssigning(false);
  };
  
  const handleRemove = async (staffId) => {
    setRemoving(staffId);
    try {
      await axios.delete(
        `${API}/work-items/${workItem.id}/assign/${staffId}?version=${workItem.version}`,
        { headers: getAuthHeaders() }
      );
      
      toast.success('Staff removed');
      onAssignmentComplete?.();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to remove staff');
    }
    setRemoving(null);
  };
  
  const isAlreadyAssigned = (staffId) => {
    return workItem?.staff_assignments?.some(a => a.staff_id === staffId);
  };
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-hidden">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <UserPlus className="w-5 h-5 text-blue-600" />
            Assign Staff to {workItem?.work_item_number}
          </DialogTitle>
          <DialogDescription>
            Select staff members to assign to this work item. The system recommends staff based on availability, workload, and customer history.
          </DialogDescription>
        </DialogHeader>
        
        <ScrollArea className="max-h-[60vh] pr-4">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
              <span className="ml-2 text-slate-600">Loading staff...</span>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Current Assignments */}
              {workItem?.staff_assignments?.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-medium text-sm text-slate-700 flex items-center gap-2">
                    <User className="w-4 h-4" />
                    Currently Assigned
                  </h4>
                  {workItem.staff_assignments.map((assignment) => (
                    <div 
                      key={assignment.staff_id}
                      className="flex items-center justify-between p-3 bg-blue-50 border border-blue-200 rounded-lg"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                          <User className="w-5 h-5 text-blue-600" />
                        </div>
                        <div>
                          <div className="font-medium text-slate-800">{assignment.staff_name}</div>
                          <Badge className={STAFF_ROLES.find(r => r.value === assignment.role)?.color || 'bg-slate-100'}>
                            {assignment.role}
                          </Badge>
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-red-600 hover:bg-red-50"
                        onClick={() => handleRemove(assignment.staff_id)}
                        disabled={removing === assignment.staff_id}
                      >
                        {removing === assignment.staff_id ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <UserMinus className="w-4 h-4" />
                        )}
                      </Button>
                    </div>
                  ))}
                  <Separator className="my-3" />
                </div>
              )}
              
              {/* Smart Recommendations */}
              {recommendations.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-medium text-sm text-slate-700 flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-amber-500" />
                    Smart Recommendations
                  </h4>
                  {recommendations.map((rec) => (
                    <div 
                      key={rec.staff_id}
                      className={`flex items-center justify-between p-3 rounded-lg border transition-all ${
                        isAlreadyAssigned(rec.staff_id) 
                          ? 'bg-slate-50 border-slate-200 opacity-60' 
                          : 'bg-white border-slate-200 hover:border-blue-300 hover:shadow-sm cursor-pointer'
                      }`}
                      onClick={() => !isAlreadyAssigned(rec.staff_id) && setSelectedStaff(rec)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="relative">
                          <div className="w-10 h-10 bg-slate-100 rounded-full flex items-center justify-center">
                            <User className="w-5 h-5 text-slate-600" />
                          </div>
                          <div className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full border-2 border-white ${STATUS_COLORS[rec.status]}`} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-slate-800">{rec.staff_name}</span>
                            <Badge className="bg-amber-100 text-amber-700 text-xs">
                              Score: {rec.score}
                            </Badge>
                          </div>
                          <div className="flex flex-wrap gap-1 mt-1">
                            {rec.reasons?.map((reason, idx) => (
                              <span key={idx} className="text-xs text-slate-500">
                                {reason}{idx < rec.reasons.length - 1 ? ' •' : ''}
                              </span>
                            ))}
                          </div>
                          <div className="flex items-center gap-2 mt-1 text-xs text-slate-500">
                            <Briefcase className="w-3 h-3" />
                            {rec.assigned_today} jobs today • {rec.available_slots} slots free
                          </div>
                        </div>
                      </div>
                      {isAlreadyAssigned(rec.staff_id) ? (
                        <Badge className="bg-blue-100 text-blue-700">Assigned</Badge>
                      ) : (
                        <CheckCircle2 className={`w-5 h-5 ${selectedStaff?.staff_id === rec.staff_id ? 'text-blue-600' : 'text-slate-300'}`} />
                      )}
                    </div>
                  ))}
                  <Separator className="my-3" />
                </div>
              )}
              
              {/* All Staff */}
              <div className="space-y-2">
                <h4 className="font-medium text-sm text-slate-700 flex items-center gap-2">
                  <User className="w-4 h-4" />
                  All Staff ({allStaff.length})
                </h4>
                {allStaff
                  .filter(s => !recommendations.find(r => r.staff_id === s.staff_id))
                  .map((staff) => (
                  <div 
                    key={staff.staff_id}
                    className={`flex items-center justify-between p-3 rounded-lg border transition-all ${
                      isAlreadyAssigned(staff.staff_id) || staff.status === 'fully_occupied' || staff.status === 'on_leave'
                        ? 'bg-slate-50 border-slate-200 opacity-60' 
                        : 'bg-white border-slate-200 hover:border-blue-300 hover:shadow-sm cursor-pointer'
                    }`}
                    onClick={() => {
                      if (!isAlreadyAssigned(staff.staff_id) && staff.status !== 'fully_occupied' && staff.status !== 'on_leave') {
                        setSelectedStaff(staff);
                      }
                    }}
                  >
                    <div className="flex items-center gap-3">
                      <div className="relative">
                        <div className="w-10 h-10 bg-slate-100 rounded-full flex items-center justify-center">
                          <User className="w-5 h-5 text-slate-600" />
                        </div>
                        <div className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full border-2 border-white ${STATUS_COLORS[staff.status]}`} />
                      </div>
                      <div>
                        <div className="font-medium text-slate-800">{staff.staff_name}</div>
                        <div className="flex items-center gap-2 text-xs text-slate-500">
                          <Phone className="w-3 h-3" />
                          {staff.staff_phone}
                          <span>•</span>
                          <span>{STATUS_LABELS[staff.status]}</span>
                        </div>
                      </div>
                    </div>
                    {isAlreadyAssigned(staff.staff_id) ? (
                      <Badge className="bg-blue-100 text-blue-700">Assigned</Badge>
                    ) : staff.status === 'fully_occupied' || staff.status === 'on_leave' ? (
                      <Badge className="bg-slate-100 text-slate-500">Unavailable</Badge>
                    ) : (
                      <CheckCircle2 className={`w-5 h-5 ${selectedStaff?.staff_id === staff.staff_id ? 'text-blue-600' : 'text-slate-300'}`} />
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </ScrollArea>
        
        {/* Role Selection & Assign Button */}
        {selectedStaff && (
          <div className="border-t pt-4 mt-4 space-y-3">
            <div className="flex items-center gap-3">
              <div className="flex-1">
                <label className="text-sm text-slate-600 mb-1 block">
                  Assigning: <strong>{selectedStaff.staff_name}</strong>
                </label>
                <Select value={selectedRole} onValueChange={setSelectedRole}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select role" />
                  </SelectTrigger>
                  <SelectContent>
                    {STAFF_ROLES.map((role) => (
                      <SelectItem key={role.value} value={role.value}>
                        <Badge className={role.color}>{role.label}</Badge>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
        )}
        
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button 
            onClick={() => handleAssign(selectedStaff.staff_id, selectedRole)}
            disabled={!selectedStaff || assigning}
            className="bg-blue-600 hover:bg-blue-700"
          >
            {assigning ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Assigning...
              </>
            ) : (
              <>
                <UserPlus className="w-4 h-4 mr-2" />
                Assign Staff
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

export default StaffAssignmentPanel;
