import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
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
  Plus, 
  Edit2, 
  Trash2, 
  IndianRupee,
  Droplets,
  Wrench,
  Tag
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AdminPricingPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('services');
  const [services, setServices] = useState([]);
  const [extraCharges, setExtraCharges] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  
  // Service dialog
  const [serviceDialog, setServiceDialog] = useState(false);
  const [editingService, setEditingService] = useState(null);
  const [serviceForm, setServiceForm] = useState({
    name: '',
    service_key: '',
    description: '',
    small_min: '',
    small_max: '',
    medium_min: '',
    medium_max: '',
    large_min: '',
    large_max: '',
    is_active: true
  });
  
  // Extra charge dialog
  const [chargeDialog, setChargeDialog] = useState(false);
  const [editingCharge, setEditingCharge] = useState(null);
  const [chargeForm, setChargeForm] = useState({
    name: '',
    description: '',
    price: '',
    is_active: true
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const [servicesRes, chargesRes] = await Promise.all([
        axios.get(`${API}/admin/services`, { headers: getAuthHeaders() }),
        axios.get(`${API}/admin/extra-charges`, { headers: getAuthHeaders() })
      ]);
      setServices(servicesRes.data);
      setExtraCharges(chargesRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
      toast.error('Failed to load pricing data');
    }
    setIsLoading(false);
  };

  // Service handlers
  const openServiceDialog = (service = null) => {
    if (service) {
      setEditingService(service);
      setServiceForm({
        name: service.name,
        service_key: service.service_key,
        description: service.description,
        small_min: service.pricing.small_min,
        small_max: service.pricing.small_max,
        medium_min: service.pricing.medium_min,
        medium_max: service.pricing.medium_max,
        large_min: service.pricing.large_min,
        large_max: service.pricing.large_max,
        is_active: service.is_active
      });
    } else {
      setEditingService(null);
      setServiceForm({
        name: '',
        service_key: '',
        description: '',
        small_min: '',
        small_max: '',
        medium_min: '',
        medium_max: '',
        large_min: '',
        large_max: '',
        is_active: true
      });
    }
    setServiceDialog(true);
  };

  const handleServiceSubmit = async () => {
    try {
      const payload = {
        name: serviceForm.name,
        service_key: serviceForm.service_key,
        description: serviceForm.description,
        pricing: {
          small_min: parseInt(serviceForm.small_min) || 0,
          small_max: parseInt(serviceForm.small_max) || 0,
          medium_min: parseInt(serviceForm.medium_min) || 0,
          medium_max: parseInt(serviceForm.medium_max) || 0,
          large_min: parseInt(serviceForm.large_min) || 0,
          large_max: parseInt(serviceForm.large_max) || 0
        },
        is_active: serviceForm.is_active
      };

      if (editingService) {
        await axios.put(`${API}/admin/services/${editingService.id}`, payload, {
          headers: getAuthHeaders()
        });
        toast.success('Service updated successfully');
      } else {
        await axios.post(`${API}/admin/services`, payload, {
          headers: getAuthHeaders()
        });
        toast.success('Service created successfully');
      }
      setServiceDialog(false);
      fetchData();
    } catch (error) {
      console.error('Error saving service:', error);
      toast.error('Failed to save service');
    }
  };

  const handleDeleteService = async (serviceId) => {
    if (!window.confirm('Are you sure you want to delete this service?')) return;
    try {
      await axios.delete(`${API}/admin/services/${serviceId}`, {
        headers: getAuthHeaders()
      });
      toast.success('Service deleted');
      fetchData();
    } catch (error) {
      console.error('Error deleting service:', error);
      toast.error('Failed to delete service');
    }
  };

  // Extra charge handlers
  const openChargeDialog = (charge = null) => {
    if (charge) {
      setEditingCharge(charge);
      setChargeForm({
        name: charge.name,
        description: charge.description,
        price: charge.price,
        is_active: charge.is_active
      });
    } else {
      setEditingCharge(null);
      setChargeForm({
        name: '',
        description: '',
        price: '',
        is_active: true
      });
    }
    setChargeDialog(true);
  };

  const handleChargeSubmit = async () => {
    try {
      const payload = {
        name: chargeForm.name,
        description: chargeForm.description,
        price: parseInt(chargeForm.price) || 0,
        is_active: chargeForm.is_active
      };

      if (editingCharge) {
        await axios.put(`${API}/admin/extra-charges/${editingCharge.id}`, payload, {
          headers: getAuthHeaders()
        });
        toast.success('Extra charge updated successfully');
      } else {
        await axios.post(`${API}/admin/extra-charges`, payload, {
          headers: getAuthHeaders()
        });
        toast.success('Extra charge created successfully');
      }
      setChargeDialog(false);
      fetchData();
    } catch (error) {
      console.error('Error saving extra charge:', error);
      toast.error('Failed to save extra charge');
    }
  };

  const handleDeleteCharge = async (chargeId) => {
    if (!window.confirm('Are you sure you want to delete this extra charge?')) return;
    try {
      await axios.delete(`${API}/admin/extra-charges/${chargeId}`, {
        headers: getAuthHeaders()
      });
      toast.success('Extra charge deleted');
      fetchData();
    } catch (error) {
      console.error('Error deleting extra charge:', error);
      toast.error('Failed to delete extra charge');
    }
  };

  const getServiceIcon = (key) => {
    return key === 'setup' ? Droplets : Wrench;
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
            <div className="w-10 h-10 bg-emerald-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-600/30">
              <IndianRupee className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-xl font-bold text-slate-900">Services & Pricing</h1>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-2 mb-6">
            <TabsTrigger value="services" data-testid="tab-services">
              <Droplets className="w-4 h-4 mr-2" /> Services ({services.length})
            </TabsTrigger>
            <TabsTrigger value="extras" data-testid="tab-extras">
              <Tag className="w-4 h-4 mr-2" /> Extra Charges ({extraCharges.length})
            </TabsTrigger>
          </TabsList>

          {/* Services Tab */}
          <TabsContent value="services" className="space-y-4">
            <div className="flex justify-between items-center mb-4">
              <p className="text-slate-600">Manage your service offerings and pricing</p>
              <Button
                data-testid="add-service-btn"
                onClick={() => openServiceDialog()}
                className="bg-sky-600 hover:bg-sky-700 text-white rounded-full"
              >
                <Plus className="w-4 h-4 mr-2" /> Add Service
              </Button>
            </div>

            {services.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                No services configured yet
              </div>
            ) : (
              <div className="space-y-4">
                {services.map((service) => {
                  const Icon = getServiceIcon(service.service_key);
                  return (
                    <motion.div
                      key={service.id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      data-testid={`service-item-${service.id}`}
                      className={`bg-white rounded-xl p-6 border ${
                        service.is_active ? 'border-slate-200' : 'border-slate-100 opacity-60'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex items-start gap-4">
                          <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                            service.is_active ? 'bg-sky-100' : 'bg-slate-100'
                          }`}>
                            <Icon className={`w-6 h-6 ${
                              service.is_active ? 'text-sky-600' : 'text-slate-400'
                            }`} />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-semibold text-slate-900">{service.name}</h3>
                              {!service.is_active && (
                                <span className="px-2 py-0.5 bg-slate-100 text-slate-500 rounded text-xs">
                                  Inactive
                                </span>
                              )}
                            </div>
                            <p className="text-sm text-slate-500 mt-1">{service.description}</p>
                            <p className="text-xs text-slate-400 mt-1">Key: {service.service_key}</p>
                          </div>
                        </div>
                        <div className="flex gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            data-testid={`edit-service-${service.id}-btn`}
                            onClick={() => openServiceDialog(service)}
                            className="rounded-full"
                          >
                            <Edit2 className="w-4 h-4" />
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            data-testid={`delete-service-${service.id}-btn`}
                            onClick={() => handleDeleteService(service.id)}
                            className="rounded-full text-red-600 hover:text-red-700 hover:bg-red-50"
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </div>
                      
                      {/* Pricing Grid */}
                      <div className="mt-4 pt-4 border-t border-slate-100">
                        <h4 className="text-sm font-medium text-slate-700 mb-3">Pricing by Tank Size</h4>
                        <div className="grid grid-cols-3 gap-4">
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs text-slate-500 mb-1">Small (up to 50L)</p>
                            <p className="font-semibold text-slate-900">
                              ₹{service.pricing.small_min.toLocaleString()} - ₹{service.pricing.small_max.toLocaleString()}
                            </p>
                          </div>
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs text-slate-500 mb-1">Medium (50-200L)</p>
                            <p className="font-semibold text-slate-900">
                              ₹{service.pricing.medium_min.toLocaleString()} - ₹{service.pricing.medium_max.toLocaleString()}
                            </p>
                          </div>
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs text-slate-500 mb-1">Large (200L+)</p>
                            <p className="font-semibold text-slate-900">
                              ₹{service.pricing.large_min.toLocaleString()} - ₹{service.pricing.large_max.toLocaleString()}
                            </p>
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            )}
          </TabsContent>

          {/* Extra Charges Tab */}
          <TabsContent value="extras" className="space-y-4">
            <div className="flex justify-between items-center mb-4">
              <p className="text-slate-600">Optional add-on services and charges</p>
              <Button
                data-testid="add-extra-btn"
                onClick={() => openChargeDialog()}
                className="bg-sky-600 hover:bg-sky-700 text-white rounded-full"
              >
                <Plus className="w-4 h-4 mr-2" /> Add Extra Charge
              </Button>
            </div>

            {extraCharges.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                <Tag className="w-12 h-12 text-slate-300 mx-auto mb-4" />
                <p>No extra charges configured yet</p>
                <p className="text-sm mt-2">Add optional services like canister cleaning, deep cleaning, etc.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {extraCharges.map((charge) => (
                  <motion.div
                    key={charge.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    data-testid={`extra-item-${charge.id}`}
                    className={`bg-white rounded-xl p-4 border ${
                      charge.is_active ? 'border-slate-200' : 'border-slate-100 opacity-60'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <h3 className="font-medium text-slate-900">{charge.name}</h3>
                          {!charge.is_active && (
                            <span className="px-2 py-0.5 bg-slate-100 text-slate-500 rounded text-xs">
                              Inactive
                            </span>
                          )}
                        </div>
                        <p className="text-sm text-slate-500 mt-1">{charge.description}</p>
                        <p className="font-semibold text-emerald-600 mt-2">
                          + ₹{charge.price.toLocaleString()}
                        </p>
                      </div>
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          variant="ghost"
                          data-testid={`edit-extra-${charge.id}-btn`}
                          onClick={() => openChargeDialog(charge)}
                        >
                          <Edit2 className="w-4 h-4" />
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          data-testid={`delete-extra-${charge.id}-btn`}
                          onClick={() => handleDeleteCharge(charge.id)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </TabsContent>
        </Tabs>
      </div>

      {/* Service Dialog */}
      <Dialog open={serviceDialog} onOpenChange={setServiceDialog}>
        <DialogContent className="sm:max-w-lg max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{editingService ? 'Edit Service' : 'Add New Service'}</DialogTitle>
            <DialogDescription>
              Configure service details and pricing for each tank size
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Service Name</Label>
                <Input
                  data-testid="service-name-input"
                  placeholder="e.g., Aquarium Setup"
                  value={serviceForm.name}
                  onChange={(e) => setServiceForm({...serviceForm, name: e.target.value})}
                />
              </div>
              <div className="space-y-2">
                <Label>Service Key</Label>
                <Input
                  data-testid="service-key-input"
                  placeholder="e.g., setup"
                  value={serviceForm.service_key}
                  onChange={(e) => setServiceForm({...serviceForm, service_key: e.target.value.toLowerCase()})}
                />
              </div>
            </div>
            
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea
                data-testid="service-description-input"
                placeholder="Brief description of the service"
                value={serviceForm.description}
                onChange={(e) => setServiceForm({...serviceForm, description: e.target.value})}
              />
            </div>
            
            <div className="border-t pt-4">
              <h4 className="font-medium text-slate-900 mb-3">Pricing (₹)</h4>
              
              <div className="space-y-4">
                <div>
                  <Label className="text-slate-600">Small Tank (up to 50L)</Label>
                  <div className="grid grid-cols-2 gap-2 mt-1">
                    <Input
                      type="number"
                      data-testid="small-min-input"
                      placeholder="Min"
                      value={serviceForm.small_min}
                      onChange={(e) => setServiceForm({...serviceForm, small_min: e.target.value})}
                    />
                    <Input
                      type="number"
                      data-testid="small-max-input"
                      placeholder="Max"
                      value={serviceForm.small_max}
                      onChange={(e) => setServiceForm({...serviceForm, small_max: e.target.value})}
                    />
                  </div>
                </div>
                
                <div>
                  <Label className="text-slate-600">Medium Tank (50-200L)</Label>
                  <div className="grid grid-cols-2 gap-2 mt-1">
                    <Input
                      type="number"
                      data-testid="medium-min-input"
                      placeholder="Min"
                      value={serviceForm.medium_min}
                      onChange={(e) => setServiceForm({...serviceForm, medium_min: e.target.value})}
                    />
                    <Input
                      type="number"
                      data-testid="medium-max-input"
                      placeholder="Max"
                      value={serviceForm.medium_max}
                      onChange={(e) => setServiceForm({...serviceForm, medium_max: e.target.value})}
                    />
                  </div>
                </div>
                
                <div>
                  <Label className="text-slate-600">Large Tank (200L+)</Label>
                  <div className="grid grid-cols-2 gap-2 mt-1">
                    <Input
                      type="number"
                      data-testid="large-min-input"
                      placeholder="Min"
                      value={serviceForm.large_min}
                      onChange={(e) => setServiceForm({...serviceForm, large_min: e.target.value})}
                    />
                    <Input
                      type="number"
                      data-testid="large-max-input"
                      placeholder="Max"
                      value={serviceForm.large_max}
                      onChange={(e) => setServiceForm({...serviceForm, large_max: e.target.value})}
                    />
                  </div>
                </div>
              </div>
            </div>
            
            <div className="flex items-center justify-between pt-2">
              <Label>Active</Label>
              <Switch
                data-testid="service-active-switch"
                checked={serviceForm.is_active}
                onCheckedChange={(checked) => setServiceForm({...serviceForm, is_active: checked})}
              />
            </div>
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setServiceDialog(false)}>
              Cancel
            </Button>
            <Button
              data-testid="save-service-btn"
              onClick={handleServiceSubmit}
              className="bg-sky-600 hover:bg-sky-700"
            >
              {editingService ? 'Update Service' : 'Create Service'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Extra Charge Dialog */}
      <Dialog open={chargeDialog} onOpenChange={setChargeDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{editingCharge ? 'Edit Extra Charge' : 'Add Extra Charge'}</DialogTitle>
            <DialogDescription>
              Optional add-on services like canister cleaning, deep cleaning, etc.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Name</Label>
              <Input
                data-testid="extra-name-input"
                placeholder="e.g., Canister Filter Cleaning"
                value={chargeForm.name}
                onChange={(e) => setChargeForm({...chargeForm, name: e.target.value})}
              />
            </div>
            
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea
                data-testid="extra-description-input"
                placeholder="Brief description"
                value={chargeForm.description}
                onChange={(e) => setChargeForm({...chargeForm, description: e.target.value})}
              />
            </div>
            
            <div className="space-y-2">
              <Label>Price (₹)</Label>
              <Input
                type="number"
                data-testid="extra-price-input"
                placeholder="e.g., 500"
                value={chargeForm.price}
                onChange={(e) => setChargeForm({...chargeForm, price: e.target.value})}
              />
            </div>
            
            <div className="flex items-center justify-between">
              <Label>Active</Label>
              <Switch
                data-testid="extra-active-switch"
                checked={chargeForm.is_active}
                onCheckedChange={(checked) => setChargeForm({...chargeForm, is_active: checked})}
              />
            </div>
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setChargeDialog(false)}>
              Cancel
            </Button>
            <Button
              data-testid="save-extra-btn"
              onClick={handleChargeSubmit}
              className="bg-sky-600 hover:bg-sky-700"
            >
              {editingCharge ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminPricingPage;
