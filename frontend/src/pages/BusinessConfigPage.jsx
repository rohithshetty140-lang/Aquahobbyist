import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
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
  Settings,
  Box,
  Clock,
  Tag,
  MessageSquare,
  Building2,
  Plus,
  Trash2,
  Save,
  GripVertical,
  Shield
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const BusinessConfigPage = () => {
  const { getAuthHeaders, isSuperAdmin } = useAuth();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  
  // Configuration states
  const [tankSizes, setTankSizes] = useState([]);
  const [timeSlots, setTimeSlots] = useState([]);
  const [productCategories, setProductCategories] = useState([]);
  const [faqResponses, setFaqResponses] = useState({});
  const [businessInfo, setBusinessInfo] = useState({});
  
  // Dialog states
  const [showAddTankSize, setShowAddTankSize] = useState(false);
  const [showAddTimeSlot, setShowAddTimeSlot] = useState(false);
  const [showAddCategory, setShowAddCategory] = useState(false);
  const [showAddFaq, setShowAddFaq] = useState(false);
  
  // Form states
  const [newTankSize, setNewTankSize] = useState({ key: '', label: '' });
  const [newTimeSlot, setNewTimeSlot] = useState({ slot: '', label: '', active: true });
  const [newCategory, setNewCategory] = useState({ key: '', label: '' });
  const [newFaq, setNewFaq] = useState({ key: '', response: '' });

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await axios.get(`${API}/admin/config/business`, {
        headers: getAuthHeaders()
      });
      setTankSizes(response.data.tank_sizes || []);
      setTimeSlots(response.data.time_slots || []);
      setProductCategories(response.data.product_categories || []);
      setFaqResponses(response.data.faq_responses || {});
      setBusinessInfo(response.data.business_info || {});
    } catch (error) {
      toast.error('Failed to load configuration');
    } finally {
      setIsLoading(false);
    }
  };

  const saveTankSizes = async () => {
    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/config/business/tank-sizes`, tankSizes, {
        headers: getAuthHeaders()
      });
      toast.success('Tank sizes saved');
    } catch (error) {
      toast.error('Failed to save tank sizes');
    } finally {
      setIsSaving(false);
    }
  };

  const saveTimeSlots = async () => {
    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/config/business/time-slots`, timeSlots, {
        headers: getAuthHeaders()
      });
      toast.success('Time slots saved');
    } catch (error) {
      toast.error('Failed to save time slots');
    } finally {
      setIsSaving(false);
    }
  };

  const saveCategories = async () => {
    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/config/business/categories`, productCategories, {
        headers: getAuthHeaders()
      });
      toast.success('Categories saved');
    } catch (error) {
      toast.error('Failed to save categories');
    } finally {
      setIsSaving(false);
    }
  };

  const saveFaq = async () => {
    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/config/business/faq`, faqResponses, {
        headers: getAuthHeaders()
      });
      toast.success('FAQ responses saved');
    } catch (error) {
      toast.error('Failed to save FAQ');
    } finally {
      setIsSaving(false);
    }
  };

  const saveBusinessInfo = async () => {
    setIsSaving(true);
    try {
      await axios.put(`${API}/admin/config/business/info`, businessInfo, {
        headers: getAuthHeaders()
      });
      toast.success('Business info saved');
    } catch (error) {
      toast.error('Failed to save business info');
    } finally {
      setIsSaving(false);
    }
  };

  // Add handlers
  const addTankSize = () => {
    if (!newTankSize.key || !newTankSize.label) {
      toast.error('Please fill in all fields');
      return;
    }
    setTankSizes([...tankSizes, { ...newTankSize, sort_order: tankSizes.length + 1 }]);
    setNewTankSize({ key: '', label: '' });
    setShowAddTankSize(false);
  };

  const addTimeSlot = () => {
    if (!newTimeSlot.slot || !newTimeSlot.label) {
      toast.error('Please fill in all fields');
      return;
    }
    setTimeSlots([...timeSlots, { ...newTimeSlot, sort_order: timeSlots.length + 1 }]);
    setNewTimeSlot({ slot: '', label: '', active: true });
    setShowAddTimeSlot(false);
  };

  const addCategory = () => {
    if (!newCategory.key || !newCategory.label) {
      toast.error('Please fill in all fields');
      return;
    }
    setProductCategories([...productCategories, { ...newCategory, sort_order: productCategories.length + 1 }]);
    setNewCategory({ key: '', label: '' });
    setShowAddCategory(false);
  };

  const addFaqResponse = () => {
    if (!newFaq.key || !newFaq.response) {
      toast.error('Please fill in all fields');
      return;
    }
    setFaqResponses({ ...faqResponses, [newFaq.key.toLowerCase()]: newFaq.response });
    setNewFaq({ key: '', response: '' });
    setShowAddFaq(false);
  };

  // Delete handlers
  const deleteTankSize = (index) => {
    setTankSizes(tankSizes.filter((_, i) => i !== index));
  };

  const deleteTimeSlot = (index) => {
    setTimeSlots(timeSlots.filter((_, i) => i !== index));
  };

  const deleteCategory = (index) => {
    setProductCategories(productCategories.filter((_, i) => i !== index));
  };

  const deleteFaq = (key) => {
    const newFaq = { ...faqResponses };
    delete newFaq[key];
    setFaqResponses(newFaq);
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading configuration...</div>
      </div>
    );
  }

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
              <Settings className="w-5 h-5 text-sky-600" />
              <h1 className="font-heading text-lg font-bold text-slate-900">Business Configuration</h1>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        <Tabs defaultValue="tank-sizes" className="space-y-6">
          <TabsList className="bg-white border border-slate-200 p-1">
            <TabsTrigger value="tank-sizes" className="gap-2" data-testid="tank-sizes-tab">
              <Box className="w-4 h-4" /> Tank Sizes
            </TabsTrigger>
            <TabsTrigger value="time-slots" className="gap-2" data-testid="time-slots-tab">
              <Clock className="w-4 h-4" /> Time Slots
            </TabsTrigger>
            <TabsTrigger value="categories" className="gap-2" data-testid="categories-tab">
              <Tag className="w-4 h-4" /> Categories
            </TabsTrigger>
            {isSuperAdmin() && (
              <TabsTrigger value="faq" className="gap-2" data-testid="faq-tab">
                <MessageSquare className="w-4 h-4" /> FAQ
              </TabsTrigger>
            )}
            <TabsTrigger value="business" className="gap-2" data-testid="business-tab">
              <Building2 className="w-4 h-4" /> Business
            </TabsTrigger>
          </TabsList>

          {/* Tank Sizes Tab */}
          <TabsContent value="tank-sizes">
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-semibold text-slate-900">Tank Sizes</h2>
                  <p className="text-sm text-slate-500">Configure available tank size options</p>
                </div>
                <Button onClick={() => setShowAddTankSize(true)} size="sm" data-testid="add-tank-size-btn">
                  <Plus className="w-4 h-4 mr-1" /> Add
                </Button>
              </div>
              
              <div className="space-y-2">
                {tankSizes.map((size, index) => (
                  <div key={index} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                    <GripVertical className="w-4 h-4 text-slate-400" />
                    <div className="flex-1">
                      <p className="font-medium text-slate-900">{size.label}</p>
                      <p className="text-xs text-slate-500">Key: {size.key}</p>
                    </div>
                    <Button variant="ghost" size="icon" onClick={() => deleteTankSize(index)} className="text-red-500 hover:text-red-700">
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                ))}
              </div>
              
              <div className="mt-4 pt-4 border-t border-slate-200">
                <Button onClick={saveTankSizes} disabled={isSaving} data-testid="save-tank-sizes-btn">
                  <Save className="w-4 h-4 mr-2" /> Save Tank Sizes
                </Button>
              </div>
            </motion.div>
          </TabsContent>

          {/* Time Slots Tab */}
          <TabsContent value="time-slots">
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-semibold text-slate-900">Time Slots</h2>
                  <p className="text-sm text-slate-500">Configure available booking time slots</p>
                </div>
                <Button onClick={() => setShowAddTimeSlot(true)} size="sm" data-testid="add-time-slot-btn">
                  <Plus className="w-4 h-4 mr-1" /> Add
                </Button>
              </div>
              
              <div className="space-y-2">
                {timeSlots.map((slot, index) => (
                  <div key={index} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                    <GripVertical className="w-4 h-4 text-slate-400" />
                    <div className="flex-1">
                      <p className="font-medium text-slate-900">{slot.label}</p>
                      <p className="text-xs text-slate-500">Slot: {slot.slot}</p>
                    </div>
                    <Switch
                      checked={slot.active}
                      onCheckedChange={(checked) => {
                        const updated = [...timeSlots];
                        updated[index].active = checked;
                        setTimeSlots(updated);
                      }}
                    />
                    <Button variant="ghost" size="icon" onClick={() => deleteTimeSlot(index)} className="text-red-500 hover:text-red-700">
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                ))}
              </div>
              
              <div className="mt-4 pt-4 border-t border-slate-200">
                <Button onClick={saveTimeSlots} disabled={isSaving} data-testid="save-time-slots-btn">
                  <Save className="w-4 h-4 mr-2" /> Save Time Slots
                </Button>
              </div>
            </motion.div>
          </TabsContent>

          {/* Categories Tab */}
          <TabsContent value="categories">
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-semibold text-slate-900">Product Categories</h2>
                  <p className="text-sm text-slate-500">Configure product category options</p>
                </div>
                <Button onClick={() => setShowAddCategory(true)} size="sm" data-testid="add-category-btn">
                  <Plus className="w-4 h-4 mr-1" /> Add
                </Button>
              </div>
              
              <div className="space-y-2">
                {productCategories.map((cat, index) => (
                  <div key={index} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                    <GripVertical className="w-4 h-4 text-slate-400" />
                    <div className="flex-1">
                      <p className="font-medium text-slate-900">{cat.label}</p>
                      <p className="text-xs text-slate-500">Key: {cat.key}</p>
                    </div>
                    <Button variant="ghost" size="icon" onClick={() => deleteCategory(index)} className="text-red-500 hover:text-red-700">
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                ))}
              </div>
              
              <div className="mt-4 pt-4 border-t border-slate-200">
                <Button onClick={saveCategories} disabled={isSaving} data-testid="save-categories-btn">
                  <Save className="w-4 h-4 mr-2" /> Save Categories
                </Button>
              </div>
            </motion.div>
          </TabsContent>

          {/* FAQ Tab (Super Admin Only) */}
          {isSuperAdmin() && (
            <TabsContent value="faq">
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-white rounded-xl p-6 border border-purple-200 ring-1 ring-purple-100"
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <div>
                      <h2 className="font-semibold text-slate-900">FAQ Responses</h2>
                      <p className="text-sm text-slate-500">AI quick responses for common questions</p>
                    </div>
                    <Badge className="bg-purple-100 text-purple-700 text-xs">
                      <Shield className="w-3 h-3 mr-1" /> Super Admin
                    </Badge>
                  </div>
                  <Button onClick={() => setShowAddFaq(true)} size="sm" data-testid="add-faq-btn">
                    <Plus className="w-4 h-4 mr-1" /> Add
                  </Button>
                </div>
                
                <div className="space-y-2">
                  {Object.entries(faqResponses).map(([key, response]) => (
                    <div key={key} className="p-3 bg-purple-50/50 rounded-lg border border-purple-100">
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex-1">
                          <p className="font-medium text-purple-900 capitalize">{key}</p>
                          <p className="text-sm text-slate-600 mt-1">{response}</p>
                        </div>
                        <Button variant="ghost" size="icon" onClick={() => deleteFaq(key)} className="text-red-500 hover:text-red-700 shrink-0">
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
                
                <div className="mt-4 pt-4 border-t border-slate-200">
                  <Button onClick={saveFaq} disabled={isSaving} data-testid="save-faq-btn">
                    <Save className="w-4 h-4 mr-2" /> Save FAQ Responses
                  </Button>
                </div>
              </motion.div>
            </TabsContent>
          )}

          {/* Business Info Tab */}
          <TabsContent value="business">
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-xl p-6 border border-slate-200"
            >
              <div className="mb-4">
                <h2 className="font-semibold text-slate-900">Business Information</h2>
                <p className="text-sm text-slate-500">Configure your business details</p>
              </div>
              
              <div className="space-y-4">
                <div>
                  <Label>Business Name</Label>
                  <Input
                    value={businessInfo.name || ''}
                    onChange={(e) => setBusinessInfo({ ...businessInfo, name: e.target.value })}
                    placeholder="Your Business Name"
                    data-testid="business-name-input"
                  />
                </div>
                
                <div>
                  <Label>Tagline</Label>
                  <Input
                    value={businessInfo.tagline || ''}
                    onChange={(e) => setBusinessInfo({ ...businessInfo, tagline: e.target.value })}
                    placeholder="Professional Service Provider"
                  />
                </div>
                
                <div>
                  <Label>Location</Label>
                  <Input
                    value={businessInfo.location || ''}
                    onChange={(e) => setBusinessInfo({ ...businessInfo, location: e.target.value })}
                    placeholder="City, Area"
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>WhatsApp Number</Label>
                    <Input
                      value={businessInfo.whatsapp || ''}
                      onChange={(e) => setBusinessInfo({ ...businessInfo, whatsapp: e.target.value })}
                      placeholder="91XXXXXXXXXX"
                    />
                  </div>
                  <div>
                    <Label>Instagram Handle</Label>
                    <Input
                      value={businessInfo.instagram || ''}
                      onChange={(e) => setBusinessInfo({ ...businessInfo, instagram: e.target.value })}
                      placeholder="@yourbusiness"
                    />
                  </div>
                </div>
                
                <div>
                  <Label>Email</Label>
                  <Input
                    value={businessInfo.email || ''}
                    onChange={(e) => setBusinessInfo({ ...businessInfo, email: e.target.value })}
                    placeholder="contact@yourbusiness.com"
                  />
                </div>
              </div>
              
              <div className="mt-4 pt-4 border-t border-slate-200">
                <Button onClick={saveBusinessInfo} disabled={isSaving} data-testid="save-business-btn">
                  <Save className="w-4 h-4 mr-2" /> Save Business Info
                </Button>
              </div>
            </motion.div>
          </TabsContent>
        </Tabs>
      </div>

      {/* Add Tank Size Dialog */}
      <Dialog open={showAddTankSize} onOpenChange={setShowAddTankSize}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Tank Size</DialogTitle>
            <DialogDescription>Add a new tank size option</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <Label>Key (e.g., small, medium)</Label>
              <Input
                value={newTankSize.key}
                onChange={(e) => setNewTankSize({ ...newTankSize, key: e.target.value.toLowerCase().replace(/\s/g, '_') })}
                placeholder="tank_key"
              />
            </div>
            <div>
              <Label>Label (Display Name)</Label>
              <Input
                value={newTankSize.label}
                onChange={(e) => setNewTankSize({ ...newTankSize, label: e.target.value })}
                placeholder="Small (up to 20 gallons)"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAddTankSize(false)}>Cancel</Button>
            <Button onClick={addTankSize}>Add Tank Size</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Add Time Slot Dialog */}
      <Dialog open={showAddTimeSlot} onOpenChange={setShowAddTimeSlot}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Time Slot</DialogTitle>
            <DialogDescription>Add a new booking time slot</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <Label>Slot Time (e.g., 09:00 AM)</Label>
              <Input
                value={newTimeSlot.slot}
                onChange={(e) => setNewTimeSlot({ ...newTimeSlot, slot: e.target.value })}
                placeholder="09:00 AM"
              />
            </div>
            <div>
              <Label>Label (Display Range)</Label>
              <Input
                value={newTimeSlot.label}
                onChange={(e) => setNewTimeSlot({ ...newTimeSlot, label: e.target.value })}
                placeholder="9:00 AM - 11:00 AM"
              />
            </div>
            <div className="flex items-center gap-2">
              <Switch
                checked={newTimeSlot.active}
                onCheckedChange={(checked) => setNewTimeSlot({ ...newTimeSlot, active: checked })}
              />
              <Label>Active</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAddTimeSlot(false)}>Cancel</Button>
            <Button onClick={addTimeSlot}>Add Time Slot</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Add Category Dialog */}
      <Dialog open={showAddCategory} onOpenChange={setShowAddCategory}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Product Category</DialogTitle>
            <DialogDescription>Add a new product category</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <Label>Key (e.g., food, equipment)</Label>
              <Input
                value={newCategory.key}
                onChange={(e) => setNewCategory({ ...newCategory, key: e.target.value.toLowerCase().replace(/\s/g, '_') })}
                placeholder="category_key"
              />
            </div>
            <div>
              <Label>Label (Display Name)</Label>
              <Input
                value={newCategory.label}
                onChange={(e) => setNewCategory({ ...newCategory, label: e.target.value })}
                placeholder="Fish Food"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAddCategory(false)}>Cancel</Button>
            <Button onClick={addCategory}>Add Category</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Add FAQ Dialog */}
      <Dialog open={showAddFaq} onOpenChange={setShowAddFaq}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add FAQ Response</DialogTitle>
            <DialogDescription>Add a quick AI response for a keyword</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <Label>Keyword (e.g., feeding, water change)</Label>
              <Input
                value={newFaq.key}
                onChange={(e) => setNewFaq({ ...newFaq, key: e.target.value })}
                placeholder="keyword"
              />
            </div>
            <div>
              <Label>Response</Label>
              <Textarea
                value={newFaq.response}
                onChange={(e) => setNewFaq({ ...newFaq, response: e.target.value })}
                placeholder="AI response for this keyword..."
                rows={4}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAddFaq(false)}>Cancel</Button>
            <Button onClick={addFaqResponse}>Add FAQ</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default BusinessConfigPage;
