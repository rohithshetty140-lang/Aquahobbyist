import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth, ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  Users,
  User,
  Briefcase,
  Store,
  Shield,
  Search,
  Save
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const roleConfig = {
  [ROLE_CUSTOMER]: { label: 'Customer', icon: User, color: 'bg-sky-100 text-sky-700' },
  [ROLE_EMPLOYEE]: { label: 'Staff', icon: Briefcase, color: 'bg-amber-100 text-amber-700' },
  [ROLE_SHOP_ADMIN]: { label: 'Shop Admin', icon: Store, color: 'bg-emerald-100 text-emerald-700' },
  [ROLE_SUPER_ADMIN]: { label: 'Super Admin', icon: Shield, color: 'bg-purple-100 text-purple-700' }
};

const AdminUsersPage = () => {
  const { getAuthHeaders, isSuperAdmin } = useAuth();
  const navigate = useNavigate();
  const [users, setUsers] = useState([]);
  const [filteredUsers, setFilteredUsers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  
  // Role edit dialog
  const [editDialog, setEditDialog] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [editingRoles, setEditingRoles] = useState([]);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    fetchUsers();
  }, []);

  useEffect(() => {
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      setFilteredUsers(users.filter(u => 
        u.name?.toLowerCase().includes(query) || 
        u.phone?.includes(query)
      ));
    } else {
      setFilteredUsers(users);
    }
  }, [searchQuery, users]);

  const fetchUsers = async () => {
    try {
      const response = await axios.get(`${API}/admin/users`, {
        headers: getAuthHeaders()
      });
      setUsers(response.data);
      setFilteredUsers(response.data);
    } catch (error) {
      toast.error('Failed to fetch users');
    } finally {
      setIsLoading(false);
    }
  };

  const openEditDialog = (user) => {
    setSelectedUser(user);
    setEditingRoles(user.roles || [ROLE_CUSTOMER]);
    setEditDialog(true);
  };

  const toggleRole = (role) => {
    if (role === ROLE_CUSTOMER) return; // Customer role cannot be removed
    
    if (editingRoles.includes(role)) {
      setEditingRoles(editingRoles.filter(r => r !== role));
    } else {
      setEditingRoles([...editingRoles, role]);
    }
  };

  const saveRoles = async () => {
    if (!selectedUser) return;
    
    setIsSaving(true);
    try {
      await axios.patch(
        `${API}/admin/users/${selectedUser.id}/roles`,
        { roles: editingRoles },
        { headers: getAuthHeaders() }
      );
      toast.success('Roles updated successfully');
      setEditDialog(false);
      fetchUsers();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update roles');
    } finally {
      setIsSaving(false);
    }
  };

  const getRoleBadge = (role) => {
    const config = roleConfig[role];
    if (!config) return null;
    const Icon = config.icon;
    return (
      <Badge key={role} className={`${config.color} gap-1 text-xs`}>
        <Icon className="w-3 h-3" />
        {config.label}
      </Badge>
    );
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate('/super-admin')}
              data-testid="back-btn"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-2">
              <Users className="w-5 h-5 text-sky-600" />
              <h1 className="font-heading text-lg font-bold text-slate-900">User Management</h1>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        {/* Search */}
        <div className="relative mb-6">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input
            placeholder="Search by name or phone..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
            data-testid="user-search-input"
          />
        </div>

        {/* Role Legend */}
        <div className="bg-white rounded-xl p-4 border border-slate-200 mb-6">
          <p className="text-sm text-slate-500 mb-3">Role Legend</p>
          <div className="flex flex-wrap gap-2">
            {Object.entries(roleConfig).map(([role, config]) => {
              const Icon = config.icon;
              return (
                <div key={role} className="flex items-center gap-2 bg-slate-50 rounded-lg px-3 py-1.5">
                  <Icon className="w-4 h-4 text-slate-600" />
                  <span className="text-sm text-slate-700">{config.label}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Users List */}
        {isLoading ? (
          <div className="text-center py-12 text-slate-500">Loading users...</div>
        ) : filteredUsers.length === 0 ? (
          <div className="text-center py-12 text-slate-500">No users found</div>
        ) : (
          <div className="space-y-3">
            {filteredUsers.map((user, index) => (
              <motion.div
                key={user.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.03 }}
                data-testid={`user-item-${user.phone}`}
                className="bg-white rounded-xl p-4 border border-slate-200"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="font-semibold text-slate-900 truncate">{user.name}</h3>
                      {user.is_admin && (
                        <Badge className="bg-purple-100 text-purple-700 text-xs">Admin</Badge>
                      )}
                    </div>
                    <p className="text-sm text-slate-500 mb-2">{user.phone}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {(user.roles || [ROLE_CUSTOMER]).map(role => getRoleBadge(role))}
                    </div>
                    <p className="text-xs text-slate-400 mt-2">
                      Joined: {new Date(user.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  
                  {isSuperAdmin() && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => openEditDialog(user)}
                      data-testid={`edit-roles-${user.phone}`}
                    >
                      Edit Roles
                    </Button>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>

      {/* Edit Roles Dialog */}
      <Dialog open={editDialog} onOpenChange={setEditDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit User Roles</DialogTitle>
            <DialogDescription>
              Assign roles to {selectedUser?.name} ({selectedUser?.phone})
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            {Object.entries(roleConfig).map(([role, config]) => {
              const Icon = config.icon;
              const isChecked = editingRoles.includes(role);
              const isDisabled = role === ROLE_CUSTOMER; // Customer role is always required
              
              return (
                <div 
                  key={role} 
                  className={`flex items-center gap-3 p-3 rounded-lg border ${isChecked ? 'bg-slate-50 border-slate-300' : 'border-slate-200'}`}
                >
                  <Checkbox
                    id={`role-${role}`}
                    checked={isChecked}
                    disabled={isDisabled}
                    onCheckedChange={() => toggleRole(role)}
                    data-testid={`checkbox-role-${role}`}
                  />
                  <div className={`w-8 h-8 ${config.color} rounded-lg flex items-center justify-center`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="flex-1">
                    <label htmlFor={`role-${role}`} className="font-medium text-slate-900 cursor-pointer">
                      {config.label}
                    </label>
                    {isDisabled && (
                      <p className="text-xs text-slate-400">Required for all users</p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialog(false)}>
              Cancel
            </Button>
            <Button onClick={saveRoles} disabled={isSaving} data-testid="save-roles-btn">
              <Save className="w-4 h-4 mr-2" />
              {isSaving ? 'Saving...' : 'Save Changes'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminUsersPage;
