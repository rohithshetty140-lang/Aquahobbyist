import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Calendar } from '@/components/ui/calendar';
import { toast } from 'sonner';
import { format, addDays, isBefore, startOfDay } from 'date-fns';
import { 
  ArrowLeft, 
  Clock, 
  Calendar as CalendarIcon,
  Plus,
  X,
  Save,
  MessageSquare,
  Instagram,
  Ban
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ALL_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const DEFAULT_SLOTS = ['09:00 AM', '10:00 AM', '11:00 AM', '12:00 PM', '02:00 PM', '03:00 PM', '04:00 PM', '05:00 PM'];

const AdminSlotPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('slots');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  
  // Slot settings
  const [workingDays, setWorkingDays] = useState([]);
  const [timeSlots, setTimeSlots] = useState([]);
  const [newSlot, setNewSlot] = useState('');
  const [disabledDates, setDisabledDates] = useState([]);
  const [selectedBlockDate, setSelectedBlockDate] = useState(null);
  
  // Social settings
  const [whatsappNumber, setWhatsappNumber] = useState('');
  const [whatsappLink, setWhatsappLink] = useState('');
  const [instagramLink, setInstagramLink] = useState('');

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    setIsLoading(true);
    try {
      const [slotsRes, socialRes] = await Promise.all([
        axios.get(`${API}/admin/slots`, { headers: getAuthHeaders() }),
        axios.get(`${API}/settings/social`)
      ]);
      
      setWorkingDays(slotsRes.data.working_days || []);
      setTimeSlots(slotsRes.data.time_slots || DEFAULT_SLOTS);
      setDisabledDates(slotsRes.data.disabled_dates || []);
      
      setWhatsappNumber(socialRes.data.whatsapp_number || '');
      setWhatsappLink(socialRes.data.whatsapp_link || '');
      setInstagramLink(socialRes.data.instagram_link || '');
    } catch (error) {
      console.error('Error fetching settings:', error);
      // Set defaults on error
      setWorkingDays(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']);
      setTimeSlots(DEFAULT_SLOTS);
      setDisabledDates([]);
    }
    setIsLoading(false);
  };

  const toggleDay = (day) => {
    setWorkingDays(prev => 
      prev.includes(day) 
        ? prev.filter(d => d !== day)
        : [...prev, day]
    );
  };

  const addTimeSlot = () => {
    if (!newSlot.trim()) return;
    if (timeSlots.includes(newSlot.trim())) {
      toast.error('This slot already exists');
      return;
    }
    setTimeSlots(prev => [...prev, newSlot.trim()]);
    setNewSlot('');
  };

  const removeTimeSlot = (slot) => {
    setTimeSlots(prev => prev.filter(s => s !== slot));
  };

  const addBlockedDate = () => {
    if (!selectedBlockDate) return;
    const dateStr = format(selectedBlockDate, 'yyyy-MM-dd');
    if (disabledDates.includes(dateStr)) {
      toast.error('This date is already blocked');
      return;
    }
    setDisabledDates(prev => [...prev, dateStr].sort());
    setSelectedBlockDate(null);
    toast.success(`Blocked ${format(selectedBlockDate, 'MMM d, yyyy')}`);
  };

  const removeBlockedDate = (dateStr) => {
    setDisabledDates(prev => prev.filter(d => d !== dateStr));
  };

  const saveSlotSettings = async () => {
    if (workingDays.length === 0) {
      toast.error('Please select at least one working day');
      return;
    }
    if (timeSlots.length === 0) {
      toast.error('Please add at least one time slot');
      return;
    }

    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/slots`, {
        working_days: workingDays,
        time_slots: timeSlots,
        disabled_dates: disabledDates
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Slot settings saved successfully');
    } catch (error) {
      console.error('Error saving slots:', error);
      toast.error('Failed to save slot settings');
    }
    setIsSaving(false);
  };

  const saveSocialSettings = async () => {
    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/settings/social`, {
        whatsapp_number: whatsappNumber || null,
        whatsapp_link: whatsappLink || null,
        instagram_link: instagramLink || null
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Social links saved successfully');
    } catch (error) {
      console.error('Error saving social:', error);
      toast.error('Failed to save social links');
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
            onClick={() => navigate('/admin')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-3 flex-1">
            <div className="w-10 h-10 bg-purple-600 rounded-xl flex items-center justify-center shadow-lg shadow-purple-600/30">
              <Clock className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-xl font-bold text-slate-900">Slot & Social Management</h1>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-2 mb-6">
            <TabsTrigger value="slots" data-testid="tab-slots">
              <Calendar className="w-4 h-4 mr-2" /> Slot Management
            </TabsTrigger>
            <TabsTrigger value="social" data-testid="tab-social">
              <MessageSquare className="w-4 h-4 mr-2" /> Social Links
            </TabsTrigger>
          </TabsList>

          {/* Slot Management Tab */}
          <TabsContent value="slots" className="space-y-6">
            {/* Working Days */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <h2 className="font-heading text-lg font-semibold text-slate-900 mb-4">
                Working Days
              </h2>
              <p className="text-sm text-slate-500 mb-4">
                Select the days you're available for service
              </p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {ALL_DAYS.map((day) => (
                  <button
                    key={day}
                    data-testid={`day-${day.toLowerCase()}-btn`}
                    onClick={() => toggleDay(day)}
                    className={`p-3 rounded-xl border-2 text-center transition-all ${
                      workingDays.includes(day)
                        ? 'border-sky-500 bg-sky-50 text-sky-700'
                        : 'border-slate-200 bg-white text-slate-500 hover:border-slate-300'
                    }`}
                  >
                    <span className="font-medium">{day.slice(0, 3)}</span>
                  </button>
                ))}
              </div>
            </motion.div>

            {/* Time Slots */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <h2 className="font-heading text-lg font-semibold text-slate-900 mb-4">
                Available Time Slots
              </h2>
              <p className="text-sm text-slate-500 mb-4">
                Configure your daily time slots
              </p>
              
              {/* Current Slots */}
              <div className="flex flex-wrap gap-2 mb-4">
                {timeSlots.map((slot) => (
                  <div
                    key={slot}
                    className="flex items-center gap-2 px-3 py-2 bg-sky-50 text-sky-700 rounded-lg border border-sky-200"
                  >
                    <Clock className="w-4 h-4" />
                    <span className="text-sm font-medium">{slot}</span>
                    <button
                      data-testid={`remove-slot-${slot.replace(/[:\s]/g, '-')}-btn`}
                      onClick={() => removeTimeSlot(slot)}
                      className="text-sky-500 hover:text-red-500 transition-colors"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>

              {/* Add New Slot */}
              <div className="flex gap-2">
                <Input
                  data-testid="new-slot-input"
                  placeholder="e.g., 06:00 PM"
                  value={newSlot}
                  onChange={(e) => setNewSlot(e.target.value)}
                  className="flex-1"
                />
                <Button
                  data-testid="add-slot-btn"
                  onClick={addTimeSlot}
                  variant="outline"
                  className="rounded-lg"
                >
                  <Plus className="w-4 h-4 mr-1" /> Add Slot
                </Button>
              </div>
            </motion.div>

            {/* Blocked Dates */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <h2 className="font-heading text-lg font-semibold text-slate-900 mb-4">
                Block Specific Dates
              </h2>
              <p className="text-sm text-slate-500 mb-4">
                Block specific dates (holidays, personal days off)
              </p>
              
              <div className="grid md:grid-cols-2 gap-4">
                {/* Calendar to select dates */}
                <div className="bg-slate-50 rounded-xl p-4">
                  <Calendar
                    mode="single"
                    selected={selectedBlockDate}
                    onSelect={setSelectedBlockDate}
                    disabled={(date) => isBefore(date, startOfDay(new Date()))}
                    fromDate={new Date()}
                    toDate={addDays(new Date(), 90)}
                    className="mx-auto"
                    data-testid="block-date-calendar"
                  />
                  <Button
                    data-testid="add-blocked-date-btn"
                    onClick={addBlockedDate}
                    disabled={!selectedBlockDate}
                    variant="outline"
                    className="w-full mt-2 rounded-lg"
                  >
                    <Ban className="w-4 h-4 mr-1" /> Block Selected Date
                  </Button>
                </div>
                
                {/* List of blocked dates */}
                <div>
                  <Label className="text-slate-700 mb-2 block">Blocked Dates</Label>
                  {disabledDates.length === 0 ? (
                    <p className="text-sm text-slate-400 italic">No dates blocked yet</p>
                  ) : (
                    <div className="space-y-2 max-h-64 overflow-y-auto">
                      {disabledDates.map((dateStr) => {
                        const dateObj = new Date(dateStr + 'T00:00:00');
                        return (
                          <div
                            key={dateStr}
                            className="flex items-center justify-between px-3 py-2 bg-red-50 text-red-700 rounded-lg border border-red-200"
                          >
                            <div className="flex items-center gap-2">
                              <Ban className="w-4 h-4" />
                              <span className="text-sm font-medium">
                                {format(dateObj, 'EEE, MMM d, yyyy')}
                              </span>
                            </div>
                            <button
                              data-testid={`remove-blocked-${dateStr}-btn`}
                              onClick={() => removeBlockedDate(dateStr)}
                              className="text-red-500 hover:text-red-700 transition-colors"
                            >
                              <X className="w-4 h-4" />
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            </motion.div>

            {/* Save Button */}
            <Button
              data-testid="save-slots-btn"
              onClick={saveSlotSettings}
              disabled={isSaving}
              className="w-full h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-medium shadow-lg shadow-sky-600/30"
            >
              {isSaving ? 'Saving...' : (
                <>
                  <Save className="w-4 h-4 mr-2" /> Save Slot Settings
                </>
              )}
            </Button>

            <p className="text-sm text-slate-500 text-center">
              Changes will reflect instantly in customer booking calendar
            </p>
          </TabsContent>

          {/* Social Links Tab */}
          <TabsContent value="social" className="space-y-6">
            {/* WhatsApp */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 bg-emerald-100 rounded-xl flex items-center justify-center">
                  <MessageSquare className="w-5 h-5 text-emerald-600" />
                </div>
                <div>
                  <h2 className="font-heading text-lg font-semibold text-slate-900">WhatsApp</h2>
                  <p className="text-sm text-slate-500">Connect customers via WhatsApp</p>
                </div>
              </div>
              
              <div className="space-y-4">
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
            </motion.div>

            {/* Instagram */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
                  <Instagram className="w-5 h-5 text-purple-600" />
                </div>
                <div>
                  <h2 className="font-heading text-lg font-semibold text-slate-900">Instagram</h2>
                  <p className="text-sm text-slate-500">Connect customers via Instagram</p>
                </div>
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
            </motion.div>

            {/* Save Button */}
            <Button
              data-testid="save-social-btn"
              onClick={saveSocialSettings}
              disabled={isSaving}
              className="w-full h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-medium shadow-lg shadow-sky-600/30"
            >
              {isSaving ? 'Saving...' : (
                <>
                  <Save className="w-4 h-4 mr-2" /> Save Social Links
                </>
              )}
            </Button>

            <p className="text-sm text-slate-500 text-center">
              Once saved, icons will activate on customer home screen
            </p>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default AdminSlotPage;
