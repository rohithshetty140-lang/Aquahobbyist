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
  Users,
  CheckCircle,
  XCircle,
  Clock,
  Phone,
  User,
  MessageSquare
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const StaffRequestsPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [requests, setRequests] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  
  // Review dialog
  const [showReviewDialog, setShowReviewDialog] = useState(false);
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [reviewAction, setReviewAction] = useState(null); // 'approve' or 'reject'
  const [remarks, setRemarks] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchRequests();
  }, []);

  const fetchRequests = async () => {
    try {
      const response = await axios.get(`${API}/shop-owner/staff-requests`, {
        headers: getAuthHeaders()
      });
      setRequests(response.data);
    } catch (error) {
      console.error('Failed to fetch requests:', error);
      toast.error('Failed to load staff requests');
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

  const handleReview = async () => {
    if (!selectedRequest || !reviewAction) return;
    
    setIsSubmitting(true);
    try {
      await axios.patch(
        `${API}/shop-owner/staff-requests/${selectedRequest.id}`,
        {
          status: reviewAction === 'approve' ? 'approved' : 'rejected',
          remarks: remarks
        },
        { headers: getAuthHeaders() }
      );
      
      toast.success(reviewAction === 'approve' ? 'Staff request approved!' : 'Staff request rejected');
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
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate('/admin')}
              data-testid="back-btn"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-2">
              <Users className="w-5 h-5 text-amber-600" />
              <h1 className="font-heading text-lg font-bold text-slate-900">Staff Requests</h1>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* Pending Requests */}
        <div>
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            Pending Requests ({pendingRequests.length})
          </h2>
          
          {isLoading ? (
            <div className="text-center py-8 text-slate-500">Loading...</div>
          ) : pendingRequests.length === 0 ? (
            <div className="bg-white rounded-xl p-8 border border-slate-200 text-center text-slate-500">
              No pending staff requests
            </div>
          ) : (
            <div className="space-y-3">
              {pendingRequests.map((request, index) => (
                <motion.div
                  key={request.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="bg-white rounded-xl p-4 border border-slate-200"
                  data-testid={`pending-request-${request.id}`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <div className="w-10 h-10 bg-amber-100 rounded-full flex items-center justify-center">
                          <User className="w-5 h-5 text-amber-600" />
                        </div>
                        <div>
                          <h3 className="font-semibold text-slate-900">{request.user_name}</h3>
                          <div className="flex items-center gap-1 text-sm text-slate-500">
                            <Phone className="w-3 h-3" />
                            {request.user_phone}
                          </div>
                        </div>
                      </div>
                      
                      {request.request_message && (
                        <div className="flex items-start gap-2 mt-3 p-2 bg-slate-50 rounded-lg">
                          <MessageSquare className="w-4 h-4 text-slate-400 mt-0.5" />
                          <p className="text-sm text-slate-600">{request.request_message}</p>
                        </div>
                      )}
                      
                      <p className="text-xs text-slate-400 mt-2">
                        Requested: {new Date(request.created_at).toLocaleString()}
                      </p>
                    </div>
                    
                    <div className="flex flex-col gap-2">
                      <Button
                        size="sm"
                        className="bg-emerald-600 hover:bg-emerald-700"
                        onClick={() => openReviewDialog(request, 'approve')}
                        data-testid={`approve-btn-${request.id}`}
                      >
                        <CheckCircle className="w-4 h-4 mr-1" />
                        Approve
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        className="text-red-600 border-red-200 hover:bg-red-50"
                        onClick={() => openReviewDialog(request, 'reject')}
                        data-testid={`reject-btn-${request.id}`}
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
              Reviewed Requests ({reviewedRequests.length})
            </h2>
            
            <div className="space-y-3">
              {reviewedRequests.map((request, index) => (
                <motion.div
                  key={request.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="bg-white rounded-xl p-4 border border-slate-200 opacity-75"
                  data-testid={`reviewed-request-${request.id}`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="font-semibold text-slate-700">{request.user_name}</h3>
                        {getStatusBadge(request.status)}
                      </div>
                      <p className="text-sm text-slate-500">{request.user_phone}</p>
                      {request.remarks && (
                        <p className="text-sm text-slate-600 mt-2 italic">Remarks: {request.remarks}</p>
                      )}
                      <p className="text-xs text-slate-400 mt-2">
                        Reviewed: {request.reviewed_at ? new Date(request.reviewed_at).toLocaleString() : 'N/A'}
                      </p>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        )}
      </div>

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
              {reviewAction === 'approve' ? 'Approve Staff Request' : 'Reject Staff Request'}
            </DialogTitle>
            <DialogDescription>
              {reviewAction === 'approve' 
                ? `${selectedRequest?.user_name} will be added as staff to your shop.`
                : `${selectedRequest?.user_name}'s request will be rejected.`}
            </DialogDescription>
          </DialogHeader>
          
          <div className="py-4">
            <label className="text-sm font-medium text-slate-700">Remarks (Optional)</label>
            <Textarea
              placeholder={reviewAction === 'approve' ? 'Welcome message or notes...' : 'Reason for rejection...'}
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              data-testid="review-remarks-input"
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
              data-testid="confirm-review-btn"
            >
              {isSubmitting ? 'Processing...' : reviewAction === 'approve' ? 'Approve' : 'Reject'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default StaffRequestsPage;
