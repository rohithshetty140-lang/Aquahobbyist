import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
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
  Store,
  CheckCircle,
  XCircle,
  Clock,
  Phone,
  User,
  MapPin,
  FileText,
  Building2
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ShopRequestsPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [requests, setRequests] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  
  // Review dialog
  const [showReviewDialog, setShowReviewDialog] = useState(false);
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [reviewAction, setReviewAction] = useState(null);
  const [remarks, setRemarks] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  
  // Details dialog
  const [showDetailsDialog, setShowDetailsDialog] = useState(false);

  useEffect(() => {
    fetchRequests();
  }, []);

  const fetchRequests = async () => {
    try {
      const response = await axios.get(`${API}/admin/role-requests/shop`, {
        headers: getAuthHeaders()
      });
      setRequests(response.data);
    } catch (error) {
      console.error('Failed to fetch requests:', error);
      toast.error('Failed to load shop requests');
    } finally {
      setIsLoading(false);
    }
  };

  const openReviewDialog = (request, action) => {
    setSelectedRequest(request);
    setReviewAction(action);
    setRemarks('');
    setShowReviewDialog(true);
  };

  const openDetailsDialog = (request) => {
    setSelectedRequest(request);
    setShowDetailsDialog(true);
  };

  const handleReview = async () => {
    if (!selectedRequest || !reviewAction) return;
    
    setIsSubmitting(true);
    try {
      await axios.patch(
        `${API}/admin/role-requests/${selectedRequest.id}`,
        {
          status: reviewAction === 'approve' ? 'approved' : 'rejected',
          remarks: remarks
        },
        { headers: getAuthHeaders() }
      );
      
      toast.success(reviewAction === 'approve' ? 'Shop registration approved!' : 'Shop registration rejected');
      setShowReviewDialog(false);
      fetchRequests();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process request');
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

  const pendingRequests = requests.filter(r => r.status === 'pending');
  const reviewedRequests = requests.filter(r => r.status !== 'pending');

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-purple-50">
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
              <Store className="w-5 h-5 text-purple-600" />
              <h1 className="font-heading text-lg font-bold text-slate-900">Shop Registrations</h1>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* Pending Requests */}
        <div>
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            Pending Registrations ({pendingRequests.length})
          </h2>
          
          {isLoading ? (
            <div className="text-center py-8 text-slate-500">Loading...</div>
          ) : pendingRequests.length === 0 ? (
            <div className="bg-white rounded-xl p-8 border border-slate-200 text-center text-slate-500">
              No pending shop registrations
            </div>
          ) : (
            <div className="space-y-4">
              {pendingRequests.map((request, index) => (
                <motion.div
                  key={request.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="bg-white rounded-xl p-5 border border-slate-200"
                  data-testid={`pending-shop-${request.id}`}
                >
                  <div className="flex items-start gap-4">
                    <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center shrink-0">
                      <Store className="w-6 h-6 text-purple-600" />
                    </div>
                    
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="font-bold text-slate-900">{request.target_shop_name || request.shop_name}</h3>
                        {getStatusBadge(request.status)}
                      </div>
                      
                      <div className="space-y-1 text-sm text-slate-600">
                        <div className="flex items-center gap-2">
                          <User className="w-4 h-4 text-slate-400" />
                          <span>{request.user_name}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <Phone className="w-4 h-4 text-slate-400" />
                          <span>{request.user_phone}</span>
                        </div>
                        {request.shop_details?.address && (
                          <div className="flex items-start gap-2">
                            <MapPin className="w-4 h-4 text-slate-400 mt-0.5" />
                            <span className="line-clamp-1">{request.shop_details.address}, {request.shop_details.city}</span>
                          </div>
                        )}
                      </div>
                      
                      <p className="text-xs text-slate-400 mt-2">
                        Submitted: {new Date(request.created_at).toLocaleString()}
                      </p>
                    </div>
                    
                    <div className="flex flex-col gap-2 shrink-0">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => openDetailsDialog(request)}
                        data-testid={`view-details-${request.id}`}
                      >
                        <FileText className="w-4 h-4 mr-1" />
                        Details
                      </Button>
                      <Button
                        size="sm"
                        className="bg-emerald-600 hover:bg-emerald-700"
                        onClick={() => openReviewDialog(request, 'approve')}
                        data-testid={`approve-shop-${request.id}`}
                      >
                        <CheckCircle className="w-4 h-4 mr-1" />
                        Approve
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        className="text-red-600 border-red-200 hover:bg-red-50"
                        onClick={() => openReviewDialog(request, 'reject')}
                        data-testid={`reject-shop-${request.id}`}
                      >
                        <XCircle className="w-4 h-4 mr-1" />
                        Reject
                      </Button>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Reviewed Requests */}
        {reviewedRequests.length > 0 && (
          <div>
            <h2 className="text-lg font-semibold text-slate-900 mb-4">
              Reviewed Registrations ({reviewedRequests.length})
            </h2>
            
            <div className="space-y-3">
              {reviewedRequests.map((request, index) => (
                <motion.div
                  key={request.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="bg-white rounded-xl p-4 border border-slate-200 opacity-75"
                  data-testid={`reviewed-shop-${request.id}`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <Store className="w-4 h-4 text-slate-400" />
                        <h3 className="font-semibold text-slate-700">{request.target_shop_name || request.shop_name}</h3>
                        {getStatusBadge(request.status)}
                      </div>
                      <p className="text-sm text-slate-500">{request.user_name} • {request.user_phone}</p>
                      {request.remarks && (
                        <p className="text-sm text-slate-600 mt-2 italic">Remarks: {request.remarks}</p>
                      )}
                      <p className="text-xs text-slate-400 mt-2">
                        Reviewed: {request.reviewed_at ? new Date(request.reviewed_at).toLocaleString() : 'N/A'}
                        {request.reviewer_name && ` by ${request.reviewer_name}`}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => openDetailsDialog(request)}
                    >
                      <FileText className="w-4 h-4" />
                    </Button>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Details Dialog */}
      <Dialog open={showDetailsDialog} onOpenChange={setShowDetailsDialog}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Building2 className="w-5 h-5 text-purple-600" />
              Business Details
            </DialogTitle>
          </DialogHeader>
          
          {selectedRequest?.shop_details && (
            <div className="space-y-4 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-slate-500">Shop Name</label>
                  <p className="font-medium text-slate-900">{selectedRequest.shop_details.name}</p>
                </div>
                <div>
                  <label className="text-xs text-slate-500">Business Phone</label>
                  <p className="font-medium text-slate-900">{selectedRequest.shop_details.business_phone || selectedRequest.user_phone}</p>
                </div>
                <div>
                  <label className="text-xs text-slate-500">Owner Name</label>
                  <p className="font-medium text-slate-900">{selectedRequest.shop_details.owner_name || selectedRequest.user_name}</p>
                </div>
                <div>
                  <label className="text-xs text-slate-500">Email</label>
                  <p className="font-medium text-slate-900 break-all">{selectedRequest.shop_details.email || '—'}</p>
                </div>
              </div>
              
              <div>
                <label className="text-xs text-slate-500">Address</label>
                <p className="font-medium text-slate-900">
                  {selectedRequest.shop_details.address}
                  {selectedRequest.shop_details.city && `, ${selectedRequest.shop_details.city}`}
                  {selectedRequest.shop_details.state && `, ${selectedRequest.shop_details.state}`}
                  {selectedRequest.shop_details.pincode && ` - ${selectedRequest.shop_details.pincode}`}
                </p>
              </div>

              <div>
                <label className="text-xs text-slate-500">Aadhar Card</label>
                {selectedRequest.shop_details.aadhar_url ? (
                  <a
                    href={`${process.env.REACT_APP_BACKEND_URL}${selectedRequest.shop_details.aadhar_url}`}
                    target="_blank"
                    rel="noreferrer"
                    className="block mt-1"
                    data-testid="aadhar-view-link"
                  >
                    <img
                      src={`${process.env.REACT_APP_BACKEND_URL}${selectedRequest.shop_details.aadhar_url}`}
                      alt="Aadhar card submitted by the applicant"
                      className="w-full max-h-48 object-contain rounded-lg border border-slate-200 bg-slate-50"
                    />
                    <span className="text-xs text-purple-600">Open full size</span>
                  </a>
                ) : (
                  <p className="text-sm text-amber-700">Not submitted</p>
                )}
              </div>
              
              {selectedRequest.shop_details.gst_number && (
                <div>
                  <label className="text-xs text-slate-500">GST Number</label>
                  <p className="font-medium text-slate-900">{selectedRequest.shop_details.gst_number}</p>
                </div>
              )}
              
              {selectedRequest.shop_details.description && (
                <div>
                  <label className="text-xs text-slate-500">Description</label>
                  <p className="text-sm text-slate-700">{selectedRequest.shop_details.description}</p>
                </div>
              )}
              
              <div className="pt-4 border-t border-slate-200">
                <label className="text-xs text-slate-500">Owner Information</label>
                <div className="flex items-center gap-2 mt-1">
                  <User className="w-4 h-4 text-slate-400" />
                  <span className="text-slate-900">{selectedRequest.user_name}</span>
                </div>
                <div className="flex items-center gap-2 mt-1">
                  <Phone className="w-4 h-4 text-slate-400" />
                  <span className="text-slate-900">{selectedRequest.user_phone}</span>
                </div>
              </div>
            </div>
          )}
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDetailsDialog(false)}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Review Dialog */}
      <Dialog open={showReviewDialog} onOpenChange={setShowReviewDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              {reviewAction === 'approve' ? (
                <CheckCircle className="w-5 h-5 text-emerald-600" />
              ) : (
                <XCircle className="w-5 h-5 text-red-600" />
              )}
              {reviewAction === 'approve' ? 'Approve Shop Registration' : 'Reject Shop Registration'}
            </DialogTitle>
            <DialogDescription>
              {reviewAction === 'approve' 
                ? `"${selectedRequest?.target_shop_name}" will be activated and ${selectedRequest?.user_name} will become a Shop Admin.`
                : `"${selectedRequest?.target_shop_name}" registration will be rejected.`}
            </DialogDescription>
          </DialogHeader>
          
          <div className="py-4">
            <label className="text-sm font-medium text-slate-700">Remarks (Optional)</label>
            <Textarea
              placeholder={reviewAction === 'approve' ? 'Approval notes...' : 'Reason for rejection...'}
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              data-testid="shop-review-remarks"
            />
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowReviewDialog(false)}>
              Cancel
            </Button>
            <Button 
              onClick={handleReview} 
              disabled={isSubmitting}
              className={reviewAction === 'approve' ? 'bg-emerald-600 hover:bg-emerald-700' : 'bg-red-600 hover:bg-red-700'}
              data-testid="confirm-shop-review-btn"
            >
              {isSubmitting ? 'Processing...' : reviewAction === 'approve' ? 'Approve' : 'Reject'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ShopRequestsPage;
