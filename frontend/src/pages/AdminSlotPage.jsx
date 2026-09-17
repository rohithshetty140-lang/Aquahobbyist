import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppBack } from '@/hooks/useAppBack';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Calendar } from '@/components/ui/calendar';
import { Switch } from '@/components/ui/switch';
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
  Ban,
  Check
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ALL_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const DEFAULT_SLOTS = ['09:00 AM', '10:00 AM', '11:00 AM', '12:00 PM', '02:00 PM', '03:00 PM', '04:00 PM', '05:00 PM'];

const AdminSlotPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const back = useAppBack();
  const [activeTab, setActiveTab] = useState('slots');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  
  // Slot settings - day-wise
  const [workingDays, setWorkingDays] = useState([]);
  const [daySlots, setDaySlots] = useState({});
  const [selectedDay, setSelectedDay] = useState('Monday');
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

  const getDefaultDaySlots = () => {
    const slots = {};
    ALL_DAYS.forEach(day => {
      slots[day] = [...DEFAULT_SLOTS];
    });
    return slots;
  };

  const fetchSettings = async () => {
    setIsLoading(true);
    try {
      const [slotsRes, socialRes] = await Promise.all([
        axios.get(`${API}/admin/slots`, { headers: getAuthHeaders() }),
        axios.get(`${API}/settings/social`)
      ]);
      
      setWorkingDays(slotsRes.data.working_days || []);
      setDaySlots(slotsRes.data.day_slots || getDefaultDaySlots());
      setDisabledDates(slotsRes.data.disabled_dates || []);
      
      setWhatsappNumber(socialRes.data.whatsapp_number || '');
      setWhatsappLink(socialRes.data.whatsapp_link || '');
      setInstagramLink(socialRes.data.instagram_link || '');
    } catch (error) {
      console.error('Error fetching settings:', error);
      setWorkingDays(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']);
      setDaySlots(getDefaultDaySlots());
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

  const toggleSlotForDay = (day, slot) => {
    setDaySlots(prev => {
      const currentSlots = prev[day] || [];
      const newSlots = currentSlots.includes(slot)
        ? currentSlots.filter(s => s !== slot)
        : [...currentSlots, slot].sort((a, b) => {
            // Sort by time
            const timeA = new Date(`1970/01/01 ${a}`);
            const timeB = new Date(`1970/01/01 ${b}`);
            return timeA - timeB;
          });
      return { ...prev, [day]: newSlots };
    });
  };

  const addCustomSlotToDay = (day) => {
    if (!newSlot.trim()) return;
    const slot = newSlot.trim();
    
    setDaySlots(prev => {
      const currentSlots = prev[day] || [];
      if (currentSlots.includes(slot)) {
        toast.error('This slot already exists for ' + day);
        return prev;
      }
      const newSlots = [...currentSlots, slot].sort((a, b) => {
        const timeA = new Date(`1970/01/01 ${a}`);
        const timeB = new Date(`1970/01/01 ${b}`);
        return timeA - timeB;
      });
      return { ...prev, [day]: newSlots };
    });
    setNewSlot('');
    toast.success(`Added ${slot} to ${day}`);
  };

  const removeSlotFromDay = (day, slot) => {
    setDaySlots(prev => ({
      ...prev,
      [day]: (prev[day] || []).filter(s => s !== slot)
    }));
  };

  const copyToAllDays = (sourceDay) => {
    const sourceSlots = daySlots[sourceDay] || [];
    setDaySlots(prev => {
      const newDaySlots = { ...prev };
      ALL_DAYS.forEach(day => {
        newDaySlots[day] = [...sourceSlots];
      });
      return newDaySlots;
    });
    toast.success(`Copied ${sourceDay}'s slots to all days`);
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
    
    // Validate each working day has at least one slot
    for (const day of workingDays) {
      if (!daySlots[day] || daySlots[day].length === 0) {
        toast.error(`Please add at least one slot for ${day}`);
        return;
      }
    }

    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/slots`, {
        working_days: workingDays,
        day_slots: daySlots,
        disabled_dates: disabledDates
      }, {
        headers: getAuthHeaders()
      });
      toast.success('Slot settings saved successfully!');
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

  const currentDaySlots = daySlots[selectedDay] || [];

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={back}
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
              <CalendarIcon className="w-4 h-4 mr-2" /> Slot Management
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
              <h2 className="font-heading text-lg font-semibold text-slate-900 mb-2">
                Working Days
              </h2>
              <p className="text-sm text-slate-500 mb-4">
                Select the days you're available for service
              </p>
              <div className="grid grid-cols-4 md:grid-cols-7 gap-2">
                {ALL_DAYS.map((day) => (
                  <button
                    key={day}
                    data-testid={`day-${day.toLowerCase()}-btn`}
                    onClick={() => toggleDay(day)}
                    className={`p-3 rounded-xl border-2 text-center transition-all ${
                      workingDays.includes(day)
                        ? 'border-sky-500 bg-sky-50 text-sky-700'
                        : 'border-slate-200 bg-white text-slate-400 hover:border-slate-300'
                    }`}
                  >
                    <span className="font-medium text-sm">{day.slice(0, 3)}</span>
                    <div className="text-xs mt-1">
                      {daySlots[day]?.length || 0} slots
                    </div>
                  </button>
                ))}
              </div>
            </motion.div>

            {/* Day-wise Time Slots */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-heading text-lg font-semibold text-slate-900">
                    Day-wise Time Slots
                  </h2>
                  <p className="text-sm text-slate-500">
                    Configure different slots for each day
                  </p>
                </div>
              </div>
              
              {/* Day Selector Tabs */}
              <div className="flex flex-wrap gap-2 mb-4 pb-4 border-b border-slate-100">
                {ALL_DAYS.map((day) => (
                  <button
                    key={day}
                    data-testid={`select-day-${day.toLowerCase()}-btn`}
                    onClick={() => setSelectedDay(day)}
                    className={`px-4 py-2 rounded-full text-sm font-medium transition-all ${
                      selectedDay === day
                        ? 'bg-sky-600 text-white shadow-lg shadow-sky-600/30'
                        : workingDays.includes(day)
                        ? 'bg-sky-50 text-sky-700 hover:bg-sky-100'
                        : 'bg-slate-100 text-slate-400'
                    }`}
                  >
                    {day}
                    <span className="ml-1 text-xs opacity-75">({daySlots[day]?.length || 0})</span>
                  </button>
                ))}
              </div>

              {/* Selected Day Configuration */}
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-medium text-slate-800">
                    {selectedDay} Slots
                    {!workingDays.includes(selectedDay) && (
                      <span className="ml-2 text-xs text-amber-600 bg-amber-50 px-2 py-1 rounded">
                        (Day Off)
                      </span>
                    )}
                  </h3>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => copyToAllDays(selectedDay)}
                    className="text-xs"
                  >
                    Copy to All Days
                  </Button>
                </div>

                {/* Default slots toggle grid */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  {DEFAULT_SLOTS.map((slot) => {
                    const isActive = currentDaySlots.includes(slot);
                    return (
                      <button
                        key={slot}
                        data-testid={`toggle-slot-${selectedDay.toLowerCase()}-${slot.replace(/[:\s]/g, '-')}`}
                        onClick={() => toggleSlotForDay(selectedDay, slot)}
                        className={`p-3 rounded-xl border-2 flex items-center justify-between transition-all ${
                          isActive
                            ? 'border-emerald-500 bg-emerald-50 text-emerald-700'
                            : 'border-slate-200 bg-white text-slate-400 hover:border-slate-300'
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <Clock className="w-4 h-4" />
                          <span className="text-sm font-medium">{slot}</span>
                        </div>
                        {isActive && <Check className="w-4 h-4" />}
                      </button>
                    );
                  })}
                </div>

                {/* Custom slots for this day */}
                {currentDaySlots.filter(s => !DEFAULT_SLOTS.includes(s)).length > 0 && (
                  <div className="mt-4">
                    <p className="text-sm text-slate-500 mb-2">Custom slots:</p>
                    <div className="flex flex-wrap gap-2">
                      {currentDaySlots.filter(s => !DEFAULT_SLOTS.includes(s)).map((slot) => (
                        <div
                          key={slot}
                          className="flex items-center gap-2 px-3 py-2 bg-purple-50 text-purple-700 rounded-lg border border-purple-200"
                        >
                          <Clock className="w-4 h-4" />
                          <span className="text-sm font-medium">{slot}</span>
                          <button
                            onClick={() => removeSlotFromDay(selectedDay, slot)}
                            className="text-purple-500 hover:text-red-500 transition-colors"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Add Custom Slot */}
                <div className="flex gap-2 mt-4 pt-4 border-t border-slate-100">
                  <Input
                    data-testid="new-slot-input"
                    placeholder="e.g., 06:00 PM"
                    value={newSlot}
                    onChange={(e) => setNewSlot(e.target.value)}
                    className="flex-1"
                    onKeyPress={(e) => e.key === 'Enter' && addCustomSlotToDay(selectedDay)}
                  />
                  <Button
                    data-testid="add-slot-btn"
                    onClick={() => addCustomSlotToDay(selectedDay)}
                    variant="outline"
                    className="rounded-lg"
                  >
                    <Plus className="w-4 h-4 mr-1" /> Add to {selectedDay}
                  </Button>
                </div>
              </div>
            </motion.div>

            {/* Blocked Dates */}
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <h2 className="font-heading text-lg font-semibold text-slate-900 mb-2">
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
