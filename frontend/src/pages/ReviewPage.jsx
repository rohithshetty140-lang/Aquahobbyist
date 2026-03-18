import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { ArrowLeft, Star, Check, Clock } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ReviewPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [rating, setRating] = useState(0);
  const [hoveredRating, setHoveredRating] = useState(0);
  const [feedback, setFeedback] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [myReviews, setMyReviews] = useState([]);
  const [showForm, setShowForm] = useState(true);

  useEffect(() => {
    fetchMyReviews();
  }, []);

  const fetchMyReviews = async () => {
    try {
      const response = await axios.get(`${API}/reviews/mine`, {
        headers: getAuthHeaders()
      });
      setMyReviews(response.data);
    } catch (error) {
      console.error('Error fetching reviews:', error);
    }
  };

  const handleSubmit = async () => {
    if (rating === 0) {
      toast.error('Please select a star rating');
      return;
    }
    if (!feedback.trim()) {
      toast.error('Please add your feedback');
      return;
    }

    setIsSubmitting(true);
    try {
      await axios.post(`${API}/reviews`, {
        rating,
        feedback: feedback.trim()
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Thank you for your review! It will be published after approval.');
      setRating(0);
      setFeedback('');
      setShowForm(false);
      fetchMyReviews();
    } catch (error) {
      console.error('Review error:', error);
      toast.error(error.response?.data?.detail || 'Failed to submit review');
    }
    setIsSubmitting(false);
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'approved':
        return <span className="px-2 py-1 bg-emerald-100 text-emerald-700 rounded-full text-xs flex items-center gap-1">
          <Check className="w-3 h-3" /> Approved
        </span>;
      case 'pending':
        return <span className="px-2 py-1 bg-amber-100 text-amber-700 rounded-full text-xs flex items-center gap-1">
          <Clock className="w-3 h-3" /> Pending
        </span>;
      case 'rejected':
        return <span className="px-2 py-1 bg-red-100 text-red-700 rounded-full text-xs">Rejected</span>;
      default:
        return null;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-lg mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => navigate('/')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-3 flex-1">
            <div className="w-10 h-10 bg-amber-500 rounded-xl flex items-center justify-center shadow-lg shadow-amber-500/30">
              <Star className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-heading font-semibold text-slate-900">Give Review</h1>
              <p className="text-xs text-slate-500">Share your experience</p>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-lg mx-auto p-6 space-y-8">
        {/* Review Form */}
        {showForm && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-6 shadow-sm"
          >
            <h2 className="font-heading text-lg font-semibold text-slate-900 mb-6">
              How was your experience?
            </h2>

            {/* Star Rating */}
            <div className="mb-6">
              <Label className="text-slate-700 mb-3 block">Rating</Label>
              <div className="flex gap-2 justify-center">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    data-testid={`star-${star}-btn`}
                    onClick={() => setRating(star)}
                    onMouseEnter={() => setHoveredRating(star)}
                    onMouseLeave={() => setHoveredRating(0)}
                    className="p-1 transition-transform hover:scale-110"
                  >
                    <Star
                      className={`w-10 h-10 transition-colors ${
                        star <= (hoveredRating || rating)
                          ? 'fill-amber-400 text-amber-400'
                          : 'text-slate-300'
                      }`}
                    />
                  </button>
                ))}
              </div>
              {rating > 0 && (
                <p className="text-center text-sm text-slate-500 mt-2">
                  {rating === 5 ? 'Excellent!' : rating === 4 ? 'Very Good!' : rating === 3 ? 'Good' : rating === 2 ? 'Fair' : 'Poor'}
                </p>
              )}
            </div>

            {/* Feedback Text */}
            <div className="mb-6 space-y-2">
              <Label htmlFor="feedback" className="text-slate-700">Your Feedback</Label>
              <Textarea
                id="feedback"
                data-testid="review-feedback-input"
                placeholder="Tell us about your experience with Aquaworld Nature Gallery..."
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                className="bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl min-h-[120px]"
              />
            </div>

            <Button
              data-testid="submit-review-btn"
              onClick={handleSubmit}
              disabled={isSubmitting || rating === 0 || !feedback.trim()}
              className="w-full h-12 bg-amber-500 hover:bg-amber-600 text-white rounded-full font-medium shadow-lg shadow-amber-500/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50"
            >
              {isSubmitting ? 'Submitting...' : 'Submit Review'}
            </Button>

            <p className="text-xs text-slate-500 text-center mt-4">
              Your review will be published after approval
            </p>
          </motion.div>
        )}

        {/* My Reviews */}
        {myReviews.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-heading text-lg font-semibold text-slate-900">
                Your Reviews
              </h2>
              {!showForm && (
                <Button
                  variant="outline"
                  size="sm"
                  data-testid="write-another-review-btn"
                  onClick={() => setShowForm(true)}
                  className="rounded-full"
                >
                  Write Another
                </Button>
              )}
            </div>

            <div className="space-y-4">
              {myReviews.map((review) => (
                <div
                  key={review.id}
                  data-testid={`review-item-${review.id}`}
                  className="bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-4 shadow-sm"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-1">
                      {[1, 2, 3, 4, 5].map((star) => (
                        <Star
                          key={star}
                          className={`w-4 h-4 ${
                            star <= review.rating
                              ? 'fill-amber-400 text-amber-400'
                              : 'text-slate-300'
                          }`}
                        />
                      ))}
                    </div>
                    {getStatusBadge(review.status)}
                  </div>
                  <p className="text-sm text-slate-700">{review.feedback}</p>
                  <p className="text-xs text-slate-400 mt-2">
                    {new Date(review.created_at).toLocaleDateString()}
                  </p>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default ReviewPage;
