import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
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
import { 
  ArrowLeft, 
  User,
  Store,
  Briefcase,
  Send,
  Search,
  CheckCircle,
  XCircle,
  Clock,
  Building2,
  Phone,
  MapPin,
  FileText
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ProfilePage = () => {
  const { user, token, getAuthHeaders, hasRole, logout } = useAuth();
  const navigate = useNavigate();
  const [myRequests, setMyRequests] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  
  // Request dialogs
  const [showShopRequestDialog, setShowShopRequestDialog] = useState(false);
  const [showStaffRequestDialog, setShowStaffRequestDialog] = useState(false);
  
  // Shop request form
  const [shopForm, setShopForm] = useState({
    name: '',
    owner_name: '',
    email: '',
    address: '',
    city: '',
    state: 'Maharashtra',
    pincode: '',
    gst_number: '',
    aadhar_url: ''
  });
  const [isUploading, setIsUploading] = useState(false);
  
  // Staff request form
  const [staffForm, setStaffForm] = useState({
    target_shop_id: '',
    request_message: ''
  });
  const [shopSearchQuery, setShopSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [selectedShop, setSelectedShop] = useState(null);
  const [isSearching, setIsSearching] = useState(false);
  
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchMyRequests();
  }, []);

  const fetchMyRequests = async () => {
    try {
      const response = await axios.get(`${API}/role-requests/my`, {
        headers: getAuthHeaders()
      });
      setMyRequests(response.data);
    } catch (error) {
      console.error('Failed to fetch requests:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const searchShops = async (query) => {
    if (!query || query.length < 2) {
      setSearchResults([]);
      return;
    }
    
    setIsSearching(true);
    try {
      const response = await axios.get(`${API}/shops/search?q=${encodeURIComponent(query)}`);
      setSearchResults(response.data);
    } catch (error) {
      console.error('Search failed:', error);
    } finally {
      setIsSearching(false);
    }
  };

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      searchShops(shopSearchQuery);
    }, 300);
    return () => clearTimeout(timeoutId);
  }, [shopSearchQuery]);

  const uploadAadhar = async (file) => {
    if (!file) return;
    setIsUploading(true);
    try {
      const body = new FormData();
      body.append('file', file);
      const response = await axios.post(`${API}/upload/image`, body, { headers: { ...getAuthHeaders(), 'Content-Type': 'multipart/form-data' } });
      setShopForm(previous => ({ ...previous, aadhar_url: response.data.url }));
      toast.success('Aadhar photo uploaded');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Upload failed. Please try a clear photo under 5 MB.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleShopRequest = async () => {
    const missing = [['name', 'Shop name'], ['owner_name', 'Owner name'], ['address', 'Full address'], ['city', 'City'], ['state', 'State'], ['pincode', 'Pincode'], ['aadhar_url', 'Aadhar card photo']]
      .filter(([field]) => !String(shopForm[field] || '').trim()).map(([, label]) => label);
    if (missing.length) {
      toast.error(`Please provide: ${missing.join(', ')}`);
      return;
    }
    
    setIsSubmitting(true);
    try {
      await axios.post(`${API}/role-requests`, {
        requested_role: 'shop_admin',
        shop_details: { ...shopForm, business_phone: user?.phone },
        request_message: `Requesting to register shop: ${shopForm.name}`
      }, { headers: getAuthHeaders() });
      
      toast.success('Shop registration request submitted!');
      setShowShopRequestDialog(false);
      setShopForm({ name: '', owner_name: '', email: '', address: '', city: '', state: 'Maharashtra', pincode: '', gst_number: '', aadhar_url: '' });
      fetchMyRequests();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit request');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleStaffRequest = async () => {
    if (!selectedShop) {
      toast.error('Please select a shop');
      return;
    }
    
    setIsSubmitting(true);
    try {
      await axios.post(`${API}/role-requests`, {
        requested_role: 'employee',
        target_shop_id: selectedShop.id,
        request_message: staffForm.request_message || `Requesting to join ${selectedShop.name} as staff`
      }, { headers: getAuthHeaders() });
      
      toast.success('Staff request submitted!');
      setShowStaffRequestDialog(false);
      setStaffForm({ target_shop_id: '', request_message: '' });
      setSelectedShop(null);
      setShopSearchQuery('');
      fetchMyRequests();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit request');
    } finally {
      setIsSubmitting(false);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'pending':
        return <Badge className="bg-amber-100 text-amber-700"><Clock className="w-3 h-3 mr-1" />Pending</Badge>;
      case 'approved':
        return <Badge className="bg-emerald-100 text-emerald-700"><CheckCircle className="w-3 h-3 mr-1" />Approved</Badge>;
      case 'rejected':
        return <Badge className="bg-red-100 text-red-700"><XCircle className="w-3 h-3 mr-1" />Rejected</Badge>;
      default:
        return <Badge>{status}</Badge>;
    }
  };

  const hasPendingShopRequest = myRequests.some(r => r.requested_role === 'shop_admin' && r.status === 'pending');
  const hasPendingStaffRequest = myRequests.some(r => r.requested_role === 'employee' && r.status === 'pending');

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate('/')}
              data-testid="back-btn"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-2">
              <User className="w-5 h-5 text-sky-600" />
              <h1 className="font-heading text-lg font-bold text-slate-900">My Profile</h1>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* User Info Card */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <div className="flex items-center gap-4 mb-4">
            <div className="w-16 h-16 bg-sky-100 rounded-full flex items-center justify-center">
              <User className="w-8 h-8 text-sky-600" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-slate-900">{user?.name}</h2>
              <p className="text-slate-500">{user?.phone}</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {user?.roles?.map(role => (
              <Badge key={role} className="bg-slate-100 text-slate-700 capitalize">
                {role.replace('_', ' ')}
              </Badge>
            ))}
          </div>
        </motion.div>

        {/* Request New Role Section */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <h3 className="text-lg font-semibold text-slate-900 mb-4">Request New Role</h3>
          <p className="text-sm text-slate-500 mb-4">
            Want to become a shop owner or join a shop as staff? Submit a request below.
          </p>
          
          <div className="grid sm:grid-cols-2 gap-4">
            {/* Request Shop Owner */}
            <button
              onClick={() => setShowShopRequestDialog(true)}
              disabled={hasRole('shop_admin') || hasPendingShopRequest}
              className="p-4 border border-slate-200 rounded-xl hover:border-emerald-300 hover:bg-emerald-50 transition-all text-left disabled:opacity-50 disabled:cursor-not-allowed"
              data-testid="request-shop-owner-btn"
            >
              <div className="flex items-center gap-3 mb-2">
                <div className="w-10 h-10 bg-emerald-100 rounded-lg flex items-center justify-center">
                  <Store className="w-5 h-5 text-emerald-600" />
                </div>
                <div>
                  <h4 className="font-semibold text-slate-900">Shop Owner</h4>
                  <p className="text-xs text-slate-500">Register your business</p>
                </div>
              </div>
              {hasRole('shop_admin') && (
                <Badge className="bg-emerald-100 text-emerald-700 text-xs">Already a Shop Owner</Badge>
              )}
              {!hasRole('shop_admin') && hasPendingShopRequest && (
                <Badge className="bg-amber-100 text-amber-700 text-xs">Request Pending</Badge>
              )}
            </button>

            {/* Request Staff */}
            <button
              onClick={() => setShowStaffRequestDialog(true)}
              disabled={hasRole('employee') || hasPendingStaffRequest}
              className="p-4 border border-slate-200 rounded-xl hover:border-amber-300 hover:bg-amber-50 transition-all text-left disabled:opacity-50 disabled:cursor-not-allowed"
              data-testid="request-staff-btn"
            >
              <div className="flex items-center gap-3 mb-2">
                <div className="w-10 h-10 bg-amber-100 rounded-lg flex items-center justify-center">
                  <Briefcase className="w-5 h-5 text-amber-600" />
                </div>
                <div>
                  <h4 className="font-semibold text-slate-900">Staff Member</h4>
                  <p className="text-xs text-slate-500">Join a shop as employee</p>
                </div>
              </div>
              {hasRole('employee') && (
                <Badge className="bg-amber-100 text-amber-700 text-xs">Already Staff</Badge>
              )}
              {!hasRole('employee') && hasPendingStaffRequest && (
                <Badge className="bg-amber-100 text-amber-700 text-xs">Request Pending</Badge>
              )}
            </button>
          </div>
        </motion.div>

        {/* My Requests */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <h3 className="text-lg font-semibold text-slate-900 mb-4">My Role Requests</h3>
          
          {isLoading ? (
            <div className="text-center py-8 text-slate-500">Loading...</div>
          ) : myRequests.length === 0 ? (
            <div className="text-center py-8 text-slate-500">No role requests yet</div>
          ) : (
            <div className="space-y-3">
              {myRequests.map((request, index) => (
                <motion.div
                  key={request.id}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="p-4 border border-slate-200 rounded-lg"
                  data-testid={`request-item-${request.id}`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        {request.requested_role === 'shop_admin' ? (
                          <Store className="w-4 h-4 text-emerald-600" />
                        ) : (
                          <Briefcase className="w-4 h-4 text-amber-600" />
                        )}
                        <span className="font-medium text-slate-900 capitalize">
                          {request.requested_role.replace('_', ' ')} Request
                        </span>
                      </div>
                      {request.target_shop_name && (
                        <p className="text-sm text-slate-600">Shop: {request.target_shop_name}</p>
                      )}
                      <p className="text-xs text-slate-400 mt-1">
                        {new Date(request.created_at).toLocaleDateString()}
                      </p>
                      {request.remarks && request.status !== 'pending' && (
                        <p className="text-sm text-slate-600 mt-2 italic">
                          Remarks: {request.remarks}
                        </p>
                      )}
                    </div>
                    {getStatusBadge(request.status)}
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>

        {/* Logout Button */}
        <Button
          variant="outline"
          className="w-full text-red-600 border-red-200 hover:bg-red-50"
          onClick={() => { logout(); navigate('/login'); }}
          data-testid="logout-profile-btn"
        >
          Logout
        </Button>
      </div>

      {/* Shop Owner Request Dialog */}
      <Dialog open={showShopRequestDialog} onOpenChange={setShowShopRequestDialog}>
        <DialogContent className="max-w-md max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Store className="w-5 h-5 text-emerald-600" />
              Register Your Shop
            </DialogTitle>
            <DialogDescription>
              Submit your business details for approval as a Shop Owner.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div>
              <label className="text-sm font-medium text-slate-700">Shop Name *</label>
              <Input
                placeholder="Enter shop name"
                value={shopForm.name}
                onChange={(e) => setShopForm({...shopForm, name: e.target.value})}
                data-testid="shop-name-input"
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">Owner Name *</label>
              <Input
                placeholder="Owner's full name"
                value={shopForm.owner_name}
                onChange={(e) => setShopForm({...shopForm, owner_name: e.target.value})}
                data-testid="shop-owner-name-input"
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">Mobile Number</label>
              <Input value={user?.phone || ''} readOnly disabled data-testid="shop-phone-input" />
              <p className="text-xs text-slate-400 mt-1">Your registered number is used for the shop.</p>
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">Email</label>
              <Input
                type="email"
                placeholder="shop@example.com"
                value={shopForm.email}
                onChange={(e) => setShopForm({...shopForm, email: e.target.value})}
                data-testid="shop-email-input"
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">Full Address *</label>
              <Textarea
                placeholder="Shop / building, street, area"
                value={shopForm.address}
                onChange={(e) => setShopForm({...shopForm, address: e.target.value})}
                data-testid="shop-address-input"
              />
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="text-sm font-medium text-slate-700">City *</label>
                <Input placeholder="City" value={shopForm.city} data-testid="shop-city-input" onChange={(e) => setShopForm({...shopForm, city: e.target.value})} />
              </div>
              <div>
                <label className="text-sm font-medium text-slate-700">State *</label>
                <Input placeholder="State" value={shopForm.state} data-testid="shop-state-input" onChange={(e) => setShopForm({...shopForm, state: e.target.value})} />
              </div>
              <div>
                <label className="text-sm font-medium text-slate-700">Pincode *</label>
                <Input placeholder="Pincode" inputMode="numeric" maxLength={6} value={shopForm.pincode} data-testid="shop-pincode-input" onChange={(e) => setShopForm({...shopForm, pincode: e.target.value.replace(/\D/g, '').slice(0, 6)})} />
              </div>
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">Aadhar Card Photo *</label>
              <input
                type="file"
                accept="image/*"
                data-testid="shop-aadhar-input"
                onChange={(e) => uploadAadhar(e.target.files?.[0])}
                className="mt-1 block w-full text-sm"
              />
              {isUploading && <p className="text-xs text-slate-500 mt-1">Uploading…</p>}
              {shopForm.aadhar_url && <p className="text-xs text-emerald-700 mt-1" data-testid="aadhar-uploaded">Aadhar photo uploaded</p>}
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">GST Number (Optional)</label>
              <Input
                placeholder="GST number if available"
                value={shopForm.gst_number}
                data-testid="shop-gst-input"
                onChange={(e) => setShopForm({...shopForm, gst_number: e.target.value})}
              />
            </div>
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowShopRequestDialog(false)}>
              Cancel
            </Button>
            <Button onClick={handleShopRequest} disabled={isSubmitting} data-testid="submit-shop-request-btn">
              <Send className="w-4 h-4 mr-2" />
              {isSubmitting ? 'Submitting...' : 'Submit Request'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Staff Request Dialog */}
      <Dialog open={showStaffRequestDialog} onOpenChange={setShowStaffRequestDialog}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Briefcase className="w-5 h-5 text-amber-600" />
              Join a Shop as Staff
            </DialogTitle>
            <DialogDescription>
              Search for a shop and send a staff join request.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div>
              <label className="text-sm font-medium text-slate-700">Search Shop</label>
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <Input
                  placeholder="Search by shop name or ID..."
                  value={shopSearchQuery}
                  onChange={(e) => setShopSearchQuery(e.target.value)}
                  className="pl-10"
                  data-testid="shop-search-input"
                />
              </div>
              
              {/* Search Results */}
              {searchResults.length > 0 && (
                <div className="mt-2 border border-slate-200 rounded-lg max-h-48 overflow-y-auto">
                  {searchResults.map((shop) => (
                    <button
                      key={shop.id}
                      onClick={() => {
                        setSelectedShop(shop);
                        setShopSearchQuery(shop.name);
                        setSearchResults([]);
                      }}
                      className="w-full p-3 text-left hover:bg-slate-50 border-b border-slate-100 last:border-b-0"
                      data-testid={`shop-result-${shop.id}`}
                    >
                      <p className="font-medium text-slate-900">{shop.name}</p>
                      <p className="text-xs text-slate-500">{shop.address}, {shop.city}</p>
                    </button>
                  ))}
                </div>
              )}
              
              {shopSearchQuery.length >= 2 && searchResults.length === 0 && !isSearching && (
                <p className="text-sm text-slate-500 mt-2">No shops found</p>
              )}
            </div>
            
            {selectedShop && (
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg">
                <div className="flex items-center gap-2 mb-1">
                  <Building2 className="w-4 h-4 text-emerald-600" />
                  <span className="font-medium text-emerald-900">{selectedShop.name}</span>
                </div>
                <p className="text-sm text-emerald-700">{selectedShop.address}, {selectedShop.city}</p>
              </div>
            )}
            
            <div>
              <label className="text-sm font-medium text-slate-700">Message (Optional)</label>
              <Textarea
                placeholder="Why do you want to join this shop?"
                value={staffForm.request_message}
                onChange={(e) => setStaffForm({...staffForm, request_message: e.target.value})}
                data-testid="staff-message-input"
              />
            </div>
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowStaffRequestDialog(false)}>
              Cancel
            </Button>
            <Button onClick={handleStaffRequest} disabled={isSubmitting || !selectedShop} data-testid="submit-staff-request-btn">
              <Send className="w-4 h-4 mr-2" />
              {isSubmitting ? 'Submitting...' : 'Submit Request'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ProfilePage;
