/**
 * StaffManagementPage - Shop Owner's Staff Management Dashboard
 * 
 * Features:
 * 1. List staff members for the shop
 * 2. Add existing users as staff
 * 3. Activate/deactivate staff
 * 4. View staff details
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
import { toast } from 'sonner';
import { 
  Users, 
  UserPlus, 
  Search, 
  RefreshCcw,
  Phone,
  Mail,
  Shield,
  ShieldOff,
  Eye,
  Loader2,
  CheckCircle,
  XCircle,
  Clock,
  AlertTriangle
} from 'lucide-react';
import axios from 'axios';
import { format } from 'date-fns';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const STAFF_ROLES = [
  { value: 'employee', label: 'Employee' },
  { value: 'senior_staff', label: 'Senior Staff' },
  { value: 'manager', label: 'Manager' },
];

const STATUS_BADGES = {
  active: { color: 'bg-emerald-100 text-emerald-800', icon: CheckCircle, label: 'Active' },
  inactive: { color: 'bg-red-100 text-red-800', icon: XCircle, label: 'Inactive' },
  pending: { color: 'bg-amber-100 text-amber-800', icon: Clock, label: 'Pending' },
};

export default function StaffManagementPage() {
  const navigate = useNavigate();
  const { token, user } = useAuth();
  const { currentShop } = useShop();
  
  const [staff, setStaff] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  
  // Add Staff Dialog
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [addForm, setAddForm] = useState({ phone: '', role: 'employee' });
  const [addLoading, setAddLoading] = useState(false);
  
  // Staff Detail Dialog
  const [selectedStaff, setSelectedStaff] = useState(null);
  const [showDetailDialog, setShowDetailDialog] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  
  // Deactivate Dialog
  const [showDeactivateDialog, setShowDeactivateDialog] = useState(false);
  const [deactivateReason, setDeactivateReason] = useState('');
  const [deactivateLoading, setDeactivateLoading] = useState(false);
  const [staffToDeactivate, setStaffToDeactivate] = useState(null);

  const fetchStaff = useCallback(async () => {
    if (!currentShop?.id) return;
    
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (statusFilter) params.append('status', statusFilter);
      if (searchTerm) params.append('search', searchTerm);
      
      const res = await axios.get(`${API}/staff?${params.toString()}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setStaff(res.data.staff || []);
    } catch (err) {
      // Suppress 403 errors during shop context transition
      if (err.response?.status !== 403) {
        console.error('Failed to fetch staff:', err);
        toast.error('Failed to load staff list');
      }
    } finally {
      setLoading(false);
    }
  }, [token, currentShop, statusFilter, searchTerm]);

  useEffect(() => {
    fetchStaff();
  }, [fetchStaff]);

  const handleAddStaff = async (e) => {
    e.preventDefault();
    if (!addForm.phone) {
      toast.error('Please enter phone number');
      return;
    }
    
    setAddLoading(true);
    try {
      const res = await axios.post(`${API}/staff`, addForm, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      
      toast.success(res.data.message || 'Staff added successfully');
      setShowAddDialog(false);
      setAddForm({ phone: '', role: 'employee' });
      fetchStaff();
    } catch (err) {
      const detail = err.response?.data?.detail || 'Failed to add staff';
      toast.error(detail);
    } finally {
      setAddLoading(false);
    }
  };

  const handleViewStaffDetail = async (staffMembership) => {
    setSelectedStaff(staffMembership);
    setShowDetailDialog(true);
    setDetailLoading(true);
    
    try {
      const res = await axios.get(`${API}/staff/${staffMembership.id}`, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      setSelectedStaff(res.data);
    } catch (err) {
      console.error('Failed to fetch staff details:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleActivate = async (membership) => {
    try {
      await axios.patch(`${API}/staff/${membership.id}/activate`, {}, {
        headers: {
          Authorization: `Bearer ${token}`,
          'X-Shop-Id': currentShop.id
        }
      });
      toast.success('Staff activated successfully');
      fetchStaff();
      if (showDetailDialog) {
        handleViewStaffDetail(membership);
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to activate staff');
    }
  };

  const handleDeactivateClick = (membership) => {
    setStaffToDeactivate(membership);
    setDeactivateReason('');
    setShowDeactivateDialog(true);
  };

  const handleDeactivateConfirm = async () => {
    if (!staffToDeactivate) return;
    
    setDeactivateLoading(true);
    try {
      await axios.patch(`${API}/staff/${staffToDeactivate.id}/deactivate`, 
        { reason: deactivateReason },
        {
          headers: {
            Authorization: `Bearer ${token}`,
            'X-Shop-Id': currentShop.id
          }
        }
      );
      toast.success('Staff deactivated');
      setShowDeactivateDialog(false);
      setStaffToDeactivate(null);
      fetchStaff();
      if (showDetailDialog && selectedStaff?.id === staffToDeactivate.id) {
        setShowDetailDialog(false);
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to deactivate staff');
    } finally {
      setDeactivateLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const config = STATUS_BADGES[status] || STATUS_BADGES.pending;
    const Icon = config.icon;
    return (
      <Badge className={`${config.color} flex items-center gap-1`}>
        <Icon className="w-3 h-3" />
        {config.label}
      </Badge>
    );
  };

  if (!currentShop) {
    return (
      <div className="min-h-screen bg-slate-50">
        <CommonHeader />
        <div className="container mx-auto px-4 py-8 text-center">
          <AlertTriangle className="w-12 h-12 mx-auto text-amber-500 mb-4" />
          <h2 className="text-xl font-semibold text-slate-700">No Shop Selected</h2>
          <p className="text-slate-500 mt-2">Please select a shop to manage staff.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <CommonHeader />
      
      <main className="container mx-auto px-4 py-6" data-testid="staff-management-page">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Users className="w-7 h-7 text-blue-600" />
              Staff Management
            </h1>
            <p className="text-slate-500 mt-1">
              Manage staff for {currentShop.name}
            </p>
          </div>
          
          <Button 
            onClick={() => setShowAddDialog(true)}
            className="bg-blue-600 hover:bg-blue-700"
            data-testid="add-staff-btn"
          >
            <UserPlus className="w-4 h-4 mr-2" />
            Add Staff
          </Button>
        </div>

        {/* Filters */}
        <Card className="mb-6">
          <CardContent className="pt-4">
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
                <Input
                  placeholder="Search by name or phone..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                  data-testid="staff-search-input"
                />
              </div>
              
              <Select value={statusFilter || "all"} onValueChange={(val) => setStatusFilter(val === "all" ? "" : val)}>
                <SelectTrigger className="w-40" data-testid="status-filter">
                  <SelectValue placeholder="All Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="inactive">Inactive</SelectItem>
                  <SelectItem value="pending">Pending</SelectItem>
                </SelectContent>
              </Select>
              
              <Button variant="outline" onClick={fetchStaff} data-testid="refresh-btn">
                <RefreshCcw className="w-4 h-4" />
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Staff List */}
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          </div>
        ) : staff.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <Users className="w-12 h-12 mx-auto text-slate-300 mb-4" />
              <h3 className="text-lg font-medium text-slate-700">No Staff Found</h3>
              <p className="text-slate-500 mt-2">
                {statusFilter || searchTerm 
                  ? 'Try adjusting your filters'
                  : 'Add staff members to get started'}
              </p>
              {!statusFilter && !searchTerm && (
                <Button 
                  onClick={() => setShowAddDialog(true)}
                  className="mt-4"
                  variant="outline"
                >
                  <UserPlus className="w-4 h-4 mr-2" />
                  Add First Staff Member
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {staff.map((member) => (
              <Card 
                key={member.id} 
                className="hover:shadow-md transition-shadow"
                data-testid={`staff-card-${member.id}`}
              >
                <CardContent className="pt-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-full bg-blue-100 flex items-center justify-center">
                        <span className="text-lg font-bold text-blue-700">
                          {member.staff_name?.charAt(0)?.toUpperCase() || '?'}
                        </span>
                      </div>
                      <div>
                        <h3 className="font-semibold text-slate-900">
                          {member.staff_name}
                        </h3>
                        <div className="flex items-center gap-1 text-sm text-slate-500">
                          <Phone className="w-3 h-3" />
                          {member.staff_phone}
                        </div>
                      </div>
                    </div>
                    {getStatusBadge(member.status)}
                  </div>
                  
                  <div className="mt-4 flex items-center justify-between text-sm">
                    <span className="text-slate-500">
                      Role: <span className="font-medium text-slate-700 capitalize">{member.role}</span>
                    </span>
                    <span className="text-slate-400 text-xs">
                      Added {format(new Date(member.created_at), 'MMM d, yyyy')}
                    </span>
                  </div>
                  
                  <div className="mt-4 flex gap-2">
                    <Button 
                      variant="outline" 
                      size="sm" 
                      className="flex-1"
                      onClick={() => handleViewStaffDetail(member)}
                      data-testid={`view-staff-${member.id}`}
                    >
                      <Eye className="w-4 h-4 mr-1" />
                      View
                    </Button>
                    
                    {member.status === 'active' ? (
                      <Button 
                        variant="outline" 
                        size="sm"
                        className="text-red-600 hover:bg-red-50"
                        onClick={() => handleDeactivateClick(member)}
                        data-testid={`deactivate-staff-${member.id}`}
                      >
                        <ShieldOff className="w-4 h-4" />
                      </Button>
                    ) : (
                      <Button 
                        variant="outline" 
                        size="sm"
                        className="text-emerald-600 hover:bg-emerald-50"
                        onClick={() => handleActivate(member)}
                        data-testid={`activate-staff-${member.id}`}
                      >
                        <Shield className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>

      {/* Add Staff Dialog */}
      <Dialog open={showAddDialog} onOpenChange={setShowAddDialog}>
        <DialogContent data-testid="add-staff-dialog">
          <DialogHeader>
            <DialogTitle>Add Staff Member</DialogTitle>
            <DialogDescription>
              Add an existing Matsya user as staff to {currentShop.name}
            </DialogDescription>
          </DialogHeader>
          
          <form onSubmit={handleAddStaff}>
            <div className="space-y-4 py-4">
              <div>
                <Label htmlFor="phone">Phone Number</Label>
                <Input
                  id="phone"
                  placeholder="Enter user's phone number"
                  value={addForm.phone}
                  onChange={(e) => setAddForm({ ...addForm, phone: e.target.value })}
                  data-testid="staff-phone-input"
                />
                <p className="text-xs text-slate-500 mt-1">
                  User must already be registered in Matsya
                </p>
              </div>
              
              <div>
                <Label htmlFor="role">Role</Label>
                <Select 
                  value={addForm.role} 
                  onValueChange={(val) => setAddForm({ ...addForm, role: val })}
                >
                  <SelectTrigger data-testid="staff-role-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {STAFF_ROLES.map((role) => (
                      <SelectItem key={role.value} value={role.value}>
                        {role.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setShowAddDialog(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={addLoading} data-testid="confirm-add-staff">
                {addLoading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
                Add Staff
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Staff Detail Dialog */}
      <Dialog open={showDetailDialog} onOpenChange={setShowDetailDialog}>
        <DialogContent className="max-w-lg" data-testid="staff-detail-dialog">
          <DialogHeader>
            <DialogTitle>Staff Details</DialogTitle>
          </DialogHeader>
          
          {detailLoading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
            </div>
          ) : selectedStaff ? (
            <div className="space-y-4">
              <div className="flex items-center gap-4">
                <div className="w-16 h-16 rounded-full bg-blue-100 flex items-center justify-center">
                  <span className="text-2xl font-bold text-blue-700">
                    {selectedStaff.staff_name?.charAt(0)?.toUpperCase() || '?'}
                  </span>
                </div>
                <div>
                  <h3 className="text-xl font-semibold">{selectedStaff.staff_name}</h3>
                  <div className="flex items-center gap-2 text-slate-500">
                    <Phone className="w-4 h-4" />
                    {selectedStaff.staff_phone}
                  </div>
                  {selectedStaff.staff_email && (
                    <div className="flex items-center gap-2 text-slate-500">
                      <Mail className="w-4 h-4" />
                      {selectedStaff.staff_email}
                    </div>
                  )}
                </div>
              </div>
              
              <div className="grid grid-cols-2 gap-4 py-4 border-t border-b">
                <div>
                  <span className="text-sm text-slate-500">Status</span>
                  <div className="mt-1">{getStatusBadge(selectedStaff.status)}</div>
                </div>
                <div>
                  <span className="text-sm text-slate-500">Role</span>
                  <p className="font-medium capitalize">{selectedStaff.role}</p>
                </div>
                <div>
                  <span className="text-sm text-slate-500">Added On</span>
                  <p className="font-medium">
                    {format(new Date(selectedStaff.created_at), 'MMM d, yyyy')}
                  </p>
                </div>
                <div>
                  <span className="text-sm text-slate-500">Added By</span>
                  <p className="font-medium">{selectedStaff.created_by_name || 'Unknown'}</p>
                </div>
              </div>
              
              {selectedStaff.work_stats && Object.keys(selectedStaff.work_stats).length > 0 && (
                <div>
                  <h4 className="font-medium mb-2">Work Statistics</h4>
                  <div className="grid grid-cols-3 gap-2">
                    {Object.entries(selectedStaff.work_stats).map(([status, count]) => (
                      <div key={status} className="bg-slate-50 rounded p-2 text-center">
                        <p className="text-lg font-bold">{count}</p>
                        <p className="text-xs text-slate-500 capitalize">{status.replace('_', ' ')}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              <div className="flex gap-2 pt-4">
                {selectedStaff.status === 'active' ? (
                  <Button 
                    variant="outline" 
                    className="flex-1 text-red-600 hover:bg-red-50"
                    onClick={() => {
                      setShowDetailDialog(false);
                      handleDeactivateClick(selectedStaff);
                    }}
                  >
                    <ShieldOff className="w-4 h-4 mr-2" />
                    Deactivate
                  </Button>
                ) : (
                  <Button 
                    variant="outline" 
                    className="flex-1 text-emerald-600 hover:bg-emerald-50"
                    onClick={() => handleActivate(selectedStaff)}
                  >
                    <Shield className="w-4 h-4 mr-2" />
                    Activate
                  </Button>
                )}
                <Button variant="outline" className="flex-1" onClick={() => setShowDetailDialog(false)}>
                  Close
                </Button>
              </div>
            </div>
          ) : null}
        </DialogContent>
      </Dialog>

      {/* Deactivate Confirmation Dialog */}
      <Dialog open={showDeactivateDialog} onOpenChange={setShowDeactivateDialog}>
        <DialogContent data-testid="deactivate-staff-dialog">
          <DialogHeader>
            <DialogTitle className="text-red-600">Deactivate Staff</DialogTitle>
            <DialogDescription>
              Are you sure you want to deactivate {staffToDeactivate?.staff_name}?
              They will lose access to shop tasks until reactivated.
            </DialogDescription>
          </DialogHeader>
          
          <div className="py-4">
            <Label htmlFor="reason">Reason (optional)</Label>
            <Input
              id="reason"
              placeholder="Enter reason for deactivation..."
              value={deactivateReason}
              onChange={(e) => setDeactivateReason(e.target.value)}
              data-testid="deactivate-reason-input"
            />
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDeactivateDialog(false)}>
              Cancel
            </Button>
            <Button 
              variant="destructive" 
              onClick={handleDeactivateConfirm}
              disabled={deactivateLoading}
              data-testid="confirm-deactivate-btn"
            >
              {deactivateLoading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
              Deactivate
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
