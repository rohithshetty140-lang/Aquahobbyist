import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  Settings,
  Bot,
  Clock,
  User,
  Save,
  ShoppingBag,
  QrCode,
  Upload,
  Shield,
  MessageSquare,
  Instagram
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { apiError } from '@/lib/apiError';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AdminSettingsPage = () => {
  const { getAuthHeaders, isSuperAdmin, user } = useAuth();
  const { currentShopId, mode } = useShop();
  const platformOnly = mode === 'platform';
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  
  // Helper to get headers with shop context
  const getShopHeaders = () => {
    const headers = getAuthHeaders();
    if (currentShopId) {
      headers['X-Shop-Id'] = currentShopId;
    }
    return headers;
  };
  
  // Config state
  const [aiEnabled, setAiEnabled] = useState(true);
  const [aiDailyLimit, setAiDailyLimit] = useState(3);
  const [rescheduleRestrictionEnabled, setRescheduleRestrictionEnabled] = useState(false);
  const [rescheduleRestrictionHours, setRescheduleRestrictionHours] = useState(24);
  const [minProductOrderValue, setMinProductOrderValue] = useState(500);
  
  // UPI state
  const [upiEnabled, setUpiEnabled] = useState(false);
  const [upiId, setUpiId] = useState('');
  const [upiNumber, setUpiNumber] = useState('');
  const [upiQrUrl, setUpiQrUrl] = useState('');
  const [isUploadingQr, setIsUploadingQr] = useState(false);
  const [upiConfigured, setUpiConfigured] = useState(false);
  const [codEnabled, setCodEnabled] = useState(true);
  const [onlineEnabled, setOnlineEnabled] = useState(false);
  const [razorpayConfigured, setRazorpayConfigured] = useState(false);
  const [deliveryCharge, setDeliveryCharge] = useState(0);
  
  // Social Links state
  const [whatsappNumber, setWhatsappNumber] = useState('');
  const [whatsappLink, setWhatsappLink] = useState('');
  const [instagramLink, setInstagramLink] = useState('');

  useEffect(() => {
    fetchConfig();
    if (!platformOnly) { fetchUpiSettings(); fetchSocialLinks(); }
  }, []);

  const fetchConfig = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}${platformOnly ? '/admin/config' : '/shop-config'}`, {
        headers: getShopHeaders()
      });
      setAiEnabled(response.data.ai_enabled !== false);
      setAiDailyLimit(response.data.ai_daily_limit ?? 3);
      setRescheduleRestrictionEnabled(response.data.reschedule_restriction_enabled || false);
      setRescheduleRestrictionHours(response.data.reschedule_restriction_hours || 24);
      if (platformOnly) setMinProductOrderValue(response.data.min_product_order_value ?? 0);
    } catch (error) {
      console.error('Error fetching config:', error);
      toast.error('Failed to load settings');
    }
    setIsLoading(false);
  };

  const fetchUpiSettings = async () => {
    try {
      const response = await axios.get(`${API}/admin/upi-settings`, { headers: getShopHeaders() });
      setUpiEnabled(response.data.upi_enabled || false);
      setUpiId(response.data.upi_id || '');
      setUpiNumber(response.data.upi_number || '');
      setUpiQrUrl(response.data.upi_qr_url || '');
      setCodEnabled(response.data.cod_enabled !== false);
      setOnlineEnabled(response.data.online_enabled === true);
      setDeliveryCharge(response.data.delivery_charge ?? 0);
      setRazorpayConfigured(response.data.razorpay_configured === true);
      setMinProductOrderValue(response.data.min_product_order_value ?? 0);
      setUpiConfigured(response.data.configured !== false);
    } catch (error) {
      console.error('Error fetching UPI settings:', error);
      setUpiConfigured(false);
    }
  };

  const fetchSocialLinks = async () => {
    try {
      const response = await axios.get(`${API}/settings/social`);
      setWhatsappNumber(response.data.whatsapp_number || '');
      setWhatsappLink(response.data.whatsapp_link || '');
      setInstagramLink(response.data.instagram_link || '');
    } catch (error) {
      console.error('Error fetching social links:', error);
    }
  };

  const handleQrUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setIsUploadingQr(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const response = await axios.post(`${API}/upload/image`, formData, {
        headers: { ...getAuthHeaders(), 'Content-Type': 'multipart/form-data' }
      });
      setUpiQrUrl(response.data.url);
      toast.success('QR code uploaded!');
    } catch (error) {
      toast.error('Failed to upload QR code');
    }
    setIsUploadingQr(false);
  };

  const saveConfig = async () => {

    setIsSaving(true);
    try {
      // Only super admin can update admin phone and AI settings
      if (platformOnly) {
        await axios.put(`${API}/admin/config`, {
          ai_enabled: aiEnabled,
          ai_daily_limit: aiDailyLimit,
          reschedule_restriction_enabled: rescheduleRestrictionEnabled,
          reschedule_restriction_hours: rescheduleRestrictionHours,
          min_product_order_value: minProductOrderValue
        }, {
          headers: getAuthHeaders()
        });
      }
      
      if (!platformOnly) {
      await axios.put(`${API}/shop-config`, {
        reschedule_restriction_enabled: rescheduleRestrictionEnabled,
        reschedule_restriction_hours: Number(rescheduleRestrictionHours)
      }, { headers: getShopHeaders() });
      // Canonical payment configuration for this shop (COD / UPI / Online + checkout values)
      await axios.put(`${API}/admin/upi-settings`, {
        upi_enabled: upiEnabled,
        upi_id: upiId,
        upi_number: upiNumber,
        upi_qr_url: upiQrUrl,
        cod_enabled: codEnabled,
        online_enabled: onlineEnabled,
        min_product_order_value: Number(minProductOrderValue) || 0,
        delivery_charge: Number(deliveryCharge) || 0
      }, {
        headers: getShopHeaders()
      });
      setUpiConfigured(true);
      
      // Save social links
      await axios.put(`${API}/admin/settings/social`, {
        whatsapp_number: whatsappNumber || null,
        whatsapp_link: whatsappLink || null,
        instagram_link: instagramLink || null
      }, {
        headers: getAuthHeaders()
      });
      }
      
      toast.success('Settings saved successfully!');
    } catch (error) {
      console.error('Error saving config:', error);
      toast.error(apiError(error, 'Some settings were not saved. Please retry.'));
    }
    setIsSaving(false);
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => navigate(platformOnly ? '/super-admin' : '/shop/business')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-3 flex-1">
            <div className="w-10 h-10 bg-slate-800 rounded-xl flex items-center justify-center shadow-lg shadow-slate-800/30">
              <Settings className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-heading text-xl font-bold text-slate-900">
                {platformOnly ? 'Platform Settings' : 'Shop Settings'}
              </h1>
              {platformOnly && (
                <Badge className="bg-purple-100 text-purple-700 text-xs mt-0.5">
                  <Shield className="w-3 h-3 mr-1" /> Super Admin
                </Badge>
              )}
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6 space-y-6">
        {/* SUPER ADMIN ONLY - Admin Access */}
        {platformOnly && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white text-slate-900 rounded-lg p-6 border border-slate-300"
            data-testid="admin-account-section"
          >
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
                <User className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="font-heading text-lg font-semibold text-slate-900">Admin Access</h2>
                  <Badge className="bg-purple-100 text-purple-600 text-xs">Super Admin Only</Badge>
                </div>
                <p className="text-sm text-slate-700" data-testid="admin-account-name">{user?.name}</p>
              </div>
            </div>
            
            <div className="space-y-2">
              <Label className="text-slate-900">Signed-in mobile number</Label>
              <Input
                data-testid="admin-phone-input"
                placeholder="10-digit phone number"
                value={user?.phone || ''}
                readOnly
                className="bg-slate-50 text-slate-900 border-slate-400"
                maxLength={10}
              />
              <Button variant="link" data-testid="admin-manage-permissions" onClick={() => navigate('/admin/users')} className="text-sky-800 px-0">Manage user permissions</Button>
            </div>
          </motion.div>
        )}

        {/* SUPER ADMIN ONLY - AI Settings */}
        {platformOnly && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="bg-white rounded-xl p-6 border border-purple-200 ring-1 ring-purple-100"
          >
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
                <Bot className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="font-heading text-lg font-semibold text-slate-900">AI Assistant Settings</h2>
                  <Badge className="bg-purple-100 text-purple-600 text-xs">Super Admin Only</Badge>
                </div>
                <p className="text-sm text-slate-500">Control the Ask AI feature platform-wide</p>
              </div>
            </div>
            
            <div className="space-y-6">
              {/* Enable/Disable AI */}
              <div className="flex items-center justify-between py-3 border-b border-slate-100">
                <div>
                  <p className="font-medium text-slate-800">Enable AI Assistant</p>
                  <p className="text-sm text-slate-500">Allow customers to use Ask AI feature</p>
                </div>
                <Switch
                  data-testid="ai-enabled-switch"
                  checked={aiEnabled}
                  onCheckedChange={setAiEnabled}
                />
              </div>

              {/* Daily Limit */}
              <div className="space-y-2">
                <Label>Daily AI Question Limit per User</Label>
                <div className="flex items-center gap-4">
                  <Input
                    data-testid="ai-limit-input"
                    type="number"
                    min="0"
                    max="100"
                    value={aiDailyLimit}
                    onChange={(e) => setAiDailyLimit(parseInt(e.target.value) || 0)}
                    className="w-24"
                    disabled={!aiEnabled}
                  />
                  <span className="text-sm text-slate-500">
                    {aiDailyLimit === 0 ? 'Unlimited' : `${aiDailyLimit} questions/day`}
                  </span>
                </div>
                <p className="text-xs text-slate-400">
                  Set to 0 for unlimited. Each AI query uses credits from your Emergent LLM Key.
                </p>
              </div>
            </div>
          </motion.div>
        )}

        {!platformOnly && <>
        {/* SHOP ADMIN - Reschedule Restriction */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: isSuperAdmin() ? 0.2 : 0 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-amber-100 rounded-xl flex items-center justify-center">
              <Clock className="w-5 h-5 text-amber-600" />
            </div>
            <div>
              <h2 className="font-heading text-lg font-semibold text-slate-900">Reschedule Restriction</h2>
              <p className="text-sm text-slate-500">Prevent last-minute rescheduling</p>
            </div>
          </div>
          
          <div className="space-y-6">
            {/* Enable/Disable Restriction */}
            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div>
                <p className="font-medium text-slate-800">Enable Reschedule Restriction</p>
                <p className="text-sm text-slate-500">Block rescheduling close to booking time</p>
              </div>
              <Switch
                data-testid="reschedule-restriction-switch"
                checked={rescheduleRestrictionEnabled}
                onCheckedChange={setRescheduleRestrictionEnabled}
              />
            </div>

            {/* Restriction Hours */}
            <div className="space-y-2">
              <Label>Minimum Hours Before Booking</Label>
              <div className="flex items-center gap-2">
                {[12, 24, 48].map((hours) => (
                  <button
                    key={hours}
                    data-testid={`restriction-${hours}h-btn`}
                    onClick={() => setRescheduleRestrictionHours(hours)}
                    disabled={!rescheduleRestrictionEnabled}
                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                      rescheduleRestrictionHours === hours
                        ? 'bg-amber-600 text-white'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                    } ${!rescheduleRestrictionEnabled ? 'opacity-50 cursor-not-allowed' : ''}`}
                  >
                    {hours}h
                  </button>
                ))}
              </div>
              <p className="text-xs text-slate-400">
                Users cannot reschedule within {rescheduleRestrictionHours} hours of their booking
              </p>
            </div>
          </div>
        </motion.div>

        {/* SHOP ADMIN - Minimum Order Value */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: isSuperAdmin() ? 0.3 : 0.1 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-emerald-100 rounded-xl flex items-center justify-center">
              <ShoppingBag className="w-5 h-5 text-emerald-600" />
            </div>
            <div>
              <h2 className="font-heading text-lg font-semibold text-slate-900">Shop Settings</h2>
              <p className="text-sm text-slate-500">Configure product ordering rules</p>
            </div>
          </div>
          
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Minimum Order Value for Product-Only Orders (₹)</Label>
              <Input
                data-testid="min-order-input"
                type="number"
                min="0"
                step="50"
                value={minProductOrderValue}
                onChange={(e) => setMinProductOrderValue(parseInt(e.target.value) || 0)}
                className="w-40"
              />
              <p className="text-xs text-slate-400">
                Set to 0 to disable minimum order requirement. Customers ordering only products (no service) must meet this value.
              </p>
            </div>
            <div className="space-y-2">
              <Label>Delivery Charge (₹)</Label>
              <Input
                data-testid="delivery-charge-input"
                type="number"
                min="0"
                step="10"
                value={deliveryCharge}
                onChange={(e) => setDeliveryCharge(parseInt(e.target.value) || 0)}
                className="w-40"
              />
              <p className="text-xs text-slate-400">Added to every product order total at checkout. Set 0 for free delivery.</p>
            </div>
          </div>
        </motion.div>

        {/* SHOP ADMIN - UPI Payment Settings */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: isSuperAdmin() ? 0.4 : 0.2 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-sky-100 rounded-xl flex items-center justify-center">
              <QrCode className="w-5 h-5 text-sky-600" />
            </div>
            <div>
              <h2 className="font-heading text-lg font-semibold text-slate-900">Payment &amp; UPI</h2>
              <p className="text-sm text-slate-500">The only payment configuration for this shop</p>
            </div>
          </div>
          
          <div className="space-y-6">
            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div>
                <p className="font-medium text-slate-800">Cash on Delivery</p>
                <p className="text-sm text-slate-500">Customers pay when the order is delivered</p>
              </div>
              <Switch
                data-testid="cod-enabled-switch"
                checked={codEnabled}
                onCheckedChange={setCodEnabled}
              />
            </div>

            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div>
                <p className="font-medium text-slate-800">Pay Online (Razorpay)</p>
                <p className="text-sm text-slate-500">{razorpayConfigured ? 'Verified online payments for this shop' : 'Not connected for this shop'}</p>
              </div>
              <Switch
                data-testid="online-enabled-switch"
                disabled={!razorpayConfigured}
                checked={onlineEnabled}
                onCheckedChange={setOnlineEnabled}
              />
            </div>

            <div className="flex items-center justify-between py-3 border-b border-slate-100">
              <div>
                <p className="font-medium text-slate-800">Enable UPI Payments</p>
                <p className="text-sm text-slate-500">Show direct UPI transfer option at checkout</p>
              </div>
              <Switch
                data-testid="upi-enabled-switch"
                checked={upiEnabled}
                onCheckedChange={setUpiEnabled}
              />
            </div>

            <div className="space-y-2">
              <Label>UPI ID</Label>
              <Input
                data-testid="upi-id-input"
                placeholder="yourname@upi"
                value={upiId}
                onChange={(e) => setUpiId(e.target.value)}
                disabled={!upiEnabled}
              />
            </div>

            <div className="space-y-2">
              <Label>UPI Number (Phone)</Label>
              <Input
                data-testid="upi-number-input"
                placeholder="10-digit phone"
                value={upiNumber}
                onChange={(e) => setUpiNumber(e.target.value.replace(/\D/g, '').slice(0, 10))}
                maxLength={10}
                disabled={!upiEnabled}
              />
            </div>

            <div className="space-y-2">
              <Label>QR Code Image</Label>
              {upiQrUrl && (
                <div className="mb-2">
                  <img 
                    src={upiQrUrl.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${upiQrUrl}` : upiQrUrl}
                    alt="UPI QR Code" 
                    className="w-32 h-32 object-contain bg-white border rounded-lg mx-auto"
                  />
                </div>
              )}
              <div className="flex items-center gap-2">
                <label className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium cursor-pointer transition-all ${
                  upiEnabled ? 'bg-sky-50 text-sky-700 hover:bg-sky-100 border border-sky-200' : 'bg-slate-50 text-slate-400 cursor-not-allowed border border-slate-200'
                }`}>
                  <Upload className="w-4 h-4" />
                  {isUploadingQr ? 'Uploading...' : 'Upload QR Code'}
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleQrUpload}
                    disabled={!upiEnabled || isUploadingQr}
                    className="hidden"
                    data-testid="upi-qr-upload"
                  />
                </label>
              </div>
              <p className="text-xs text-slate-400">Upload your UPI QR code image for customers to scan and pay</p>
            </div>
          </div>
        </motion.div>

        {/* SHOP ADMIN - Social Links */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: isSuperAdmin() ? 0.5 : 0.3 }}
          className="bg-white rounded-xl p-6 border border-slate-200"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-emerald-100 rounded-xl flex items-center justify-center">
              <MessageSquare className="w-5 h-5 text-emerald-600" />
            </div>
            <div>
              <h2 className="font-heading text-lg font-semibold text-slate-900">Social Links</h2>
              <p className="text-sm text-slate-500">Connect customers via social media</p>
            </div>
          </div>
          
          <div className="space-y-6">
            {/* WhatsApp */}
            <div className="space-y-4 pb-4 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <MessageSquare className="w-4 h-4 text-emerald-600" />
                <span className="font-medium text-slate-800">WhatsApp</span>
              </div>
              <div className="space-y-2">
                <Label>WhatsApp Number (with country code)</Label>
                <Input
                  data-testid="whatsapp-number-input"
                  placeholder="e.g., 919876543210"
                  value={whatsappNumber}
                  onChange={(e) => setWhatsappNumber(e.target.value.replace(/\D/g, ''))}
                />
                <p className="text-xs text-slate-400">Enter without + or spaces (e.g., 919876543210)</p>
              </div>
              <div className="space-y-2">
                <Label>Or WhatsApp Business Link</Label>
                <Input
                  data-testid="whatsapp-link-input"
                  placeholder="https://wa.me/919876543210"
                  value={whatsappLink}
                  onChange={(e) => setWhatsappLink(e.target.value)}
                />
              </div>
            </div>

            {/* Instagram */}
            <div className="space-y-4">
              <div className="flex items-center gap-2">
                <Instagram className="w-4 h-4 text-purple-600" />
                <span className="font-medium text-slate-800">Instagram</span>
              </div>
              <div className="space-y-2">
                <Label>Instagram Profile Link</Label>
                <Input
                  data-testid="instagram-link-input"
                  placeholder="https://instagram.com/yourprofile"
                  value={instagramLink}
                  onChange={(e) => setInstagramLink(e.target.value)}
                />
              </div>
            </div>
          </div>
        </motion.div>

        </>}
        <div className="h-20" />
      </div>

      {/* Sticky Save Button */}
      <div className="fixed bottom-0 left-0 right-0 bg-white/90 backdrop-blur-lg border-t border-slate-100 p-4 z-30">
        <div className="max-w-4xl mx-auto">
          <Button
            data-testid="save-settings-btn"
            onClick={saveConfig}
            disabled={isSaving}
            className="w-full h-12 bg-slate-800 hover:bg-slate-900 text-white rounded-full font-medium"
          >
            {isSaving ? 'Saving...' : (
              <>
                <Save className="w-4 h-4 mr-2" /> Save All Settings
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default AdminSettingsPage;
