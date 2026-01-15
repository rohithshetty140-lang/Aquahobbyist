import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { ArrowLeft, MapPin, Check } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AddressPage = () => {
  const { user, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [form, setForm] = useState({
    address_line1: '',
    address_line2: '',
    landmark: '',
    city: 'Thane',
    pincode: ''
  });

  useEffect(() => {
    // Load existing address from user
    if (user) {
      setForm({
        address_line1: user.address_line1 || '',
        address_line2: user.address_line2 || '',
        landmark: user.landmark || '',
        city: user.city || 'Thane',
        pincode: user.pincode || ''
      });
    }
  }, [user]);

  const handleSave = async () => {
    if (!form.address_line1.trim()) {
      toast.error('Please enter your address');
      return;
    }
    if (!form.pincode.trim() || form.pincode.length !== 6) {
      toast.error('Please enter a valid 6-digit pincode');
      return;
    }

    setIsSaving(true);
    try {
      await axios.put(`${API}/auth/address`, form, {
        headers: getAuthHeaders()
      });
      toast.success('Address saved successfully!');
      // Refresh user data
      window.location.reload();
    } catch (error) {
      console.error('Error saving address:', error);
      toast.error('Failed to save address');
    }
    setIsSaving(false);
  };

  const hasAddress = user?.address_line1;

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
            <div className="w-10 h-10 bg-emerald-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-600/30">
              <MapPin className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-heading font-semibold text-slate-900">Service Address</h1>
              <p className="text-xs text-slate-500">Where should we come?</p>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-lg mx-auto p-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* Current Address Card (if exists) */}
          {hasAddress && (
            <div className="bg-emerald-50 rounded-2xl p-4 border border-emerald-200">
              <div className="flex items-start gap-3">
                <Check className="w-5 h-5 text-emerald-600 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-emerald-800">Current Address</p>
                  <p className="text-sm text-emerald-700 mt-1">
                    {user.address_line1}
                    {user.address_line2 && `, ${user.address_line2}`}
                    {user.landmark && `, Near ${user.landmark}`}
                    {user.city && `, ${user.city}`}
                    {user.pincode && ` - ${user.pincode}`}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Address Form */}
          <div className="bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-6 shadow-sm">
            <h2 className="font-heading text-lg font-semibold text-slate-900 mb-6">
              {hasAddress ? 'Update Address' : 'Add Your Service Address'}
            </h2>

            <div className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="address_line1" className="text-slate-700">
                  Address Line 1 <span className="text-red-500">*</span>
                </Label>
                <Input
                  id="address_line1"
                  data-testid="address-line1-input"
                  placeholder="House/Flat No., Building Name"
                  value={form.address_line1}
                  onChange={(e) => setForm({...form, address_line1: e.target.value})}
                  className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="address_line2" className="text-slate-700">
                  Address Line 2
                </Label>
                <Input
                  id="address_line2"
                  data-testid="address-line2-input"
                  placeholder="Street, Area, Colony"
                  value={form.address_line2}
                  onChange={(e) => setForm({...form, address_line2: e.target.value})}
                  className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="landmark" className="text-slate-700">
                  Landmark
                </Label>
                <Input
                  id="landmark"
                  data-testid="landmark-input"
                  placeholder="Near school, temple, mall..."
                  value={form.landmark}
                  onChange={(e) => setForm({...form, landmark: e.target.value})}
                  className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="city" className="text-slate-700">
                    City <span className="text-red-500">*</span>
                  </Label>
                  <Input
                    id="city"
                    data-testid="city-input"
                    placeholder="City"
                    value={form.city}
                    onChange={(e) => setForm({...form, city: e.target.value})}
                    className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="pincode" className="text-slate-700">
                    Pincode <span className="text-red-500">*</span>
                  </Label>
                  <Input
                    id="pincode"
                    data-testid="pincode-input"
                    placeholder="6-digit"
                    value={form.pincode}
                    onChange={(e) => setForm({...form, pincode: e.target.value.replace(/\D/g, '').slice(0, 6)})}
                    className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                  />
                </div>
              </div>
            </div>

            <Button
              data-testid="save-address-btn"
              onClick={handleSave}
              disabled={isSaving}
              className="w-full h-12 mt-6 bg-emerald-600 hover:bg-emerald-700 text-white rounded-full font-medium shadow-lg shadow-emerald-600/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200"
            >
              {isSaving ? 'Saving...' : hasAddress ? 'Update Address' : 'Save Address'}
            </Button>
          </div>

          <p className="text-sm text-slate-500 text-center">
            This address will be used for all your service bookings
          </p>
        </motion.div>
      </div>
    </div>
  );
};

export default AddressPage;
