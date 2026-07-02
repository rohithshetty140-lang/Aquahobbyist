import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import BottomNav from '@/components/customer/BottomNav';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogClose, DialogFooter } from '@/components/ui/dialog';
import { toast } from 'sonner';
import { 
  User, 
  Phone, 
  MapPin, 
  ChevronRight, 
  ArrowLeft, 
  LogOut, 
  Store, 
  Bookmark,
  Droplet,
  Plus,
  Edit2,
  Trash2,
  HelpCircle,
  UserPlus,
  Home,
  Briefcase,
  Fish,
  Leaf,
  Zap,
  Clock
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const CustomerProfilePage = () => {
  const { user, logout, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [tanks, setTanks] = useState([]);
  const [addresses, setAddresses] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showTankModal, setShowTankModal] = useState(false);
  const [editingTank, setEditingTank] = useState(null);
  const [tankForm, setTankForm] = useState({
    name: '',
    size: '',
    fish: '',
    plants: '',
    filter: '',
    lights: '',
    age: '',
    notes: ''
  });

  // Shop info (future: will be fetched from user's associated shop)
  const shopInfo = {
    id: 'AQ001',
    name: 'Aquaworld Nature Gallery'
  };

  useEffect(() => {
    fetchProfile();
    fetchTanks();
  }, []);

  const fetchProfile = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/auth/me`, { headers: getAuthHeaders() });
      setProfile(response.data);
      
      // Build addresses array from profile
      const addrs = [];
      if (response.data.address_line1) {
        addrs.push({
          id: 'home',
          type: 'Home',
          icon: Home,
          line1: response.data.address_line1,
          line2: response.data.address_line2,
          city: response.data.city,
          pincode: response.data.pincode,
          landmark: response.data.landmark
        });
      }
      setAddresses(addrs);
    } catch (error) {
      console.error('Error fetching profile:', error);
    }
    setIsLoading(false);
  };

  const fetchTanks = async () => {
    try {
      // For now, tanks are stored locally. In future, this will be an API call
      const savedTanks = localStorage.getItem('myTanks');
      if (savedTanks) {
        setTanks(JSON.parse(savedTanks));
      }
    } catch (error) {
      console.error('Error fetching tanks:', error);
    }
  };

  const saveTank = () => {
    if (!tankForm.name || !tankForm.size) {
      toast.error('Please enter tank name and size');
      return;
    }

    let updatedTanks;
    if (editingTank) {
      updatedTanks = tanks.map(t => 
        t.id === editingTank.id ? { ...tankForm, id: editingTank.id } : t
      );
    } else {
      if (tanks.length >= 10) {
        toast.error('Maximum 10 tanks allowed');
        return;
      }
      const newTank = { ...tankForm, id: Date.now().toString() };
      updatedTanks = [...tanks, newTank];
    }

    setTanks(updatedTanks);
    localStorage.setItem('myTanks', JSON.stringify(updatedTanks));
    toast.success(editingTank ? 'Tank updated!' : 'Tank added!');
    resetTankForm();
  };

  const deleteTank = (tankId) => {
    const updatedTanks = tanks.filter(t => t.id !== tankId);
    setTanks(updatedTanks);
    localStorage.setItem('myTanks', JSON.stringify(updatedTanks));
    toast.success('Tank removed');
  };

  const resetTankForm = () => {
    setTankForm({ name: '', size: '', fish: '', plants: '', filter: '', lights: '', age: '', notes: '' });
    setEditingTank(null);
    setShowTankModal(false);
  };

  const openEditTank = (tank) => {
    setTankForm(tank);
    setEditingTank(tank);
    setShowTankModal(true);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const menuItems = [
    {
      id: 'addresses',
      title: 'My Addresses',
      subtitle: addresses.length > 0 ? `${addresses.length} saved address` : 'Add your service location',
      icon: MapPin,
      iconBg: 'bg-sky-100',
      iconColor: 'text-sky-600',
      action: () => navigate('/address')
    },
    {
      id: 'role-request',
      title: 'Request New Role',
      subtitle: 'Apply for Staff or Shop Admin',
      icon: UserPlus,
      iconBg: 'bg-purple-100',
      iconColor: 'text-purple-600',
      action: () => navigate('/profile/role-request')
    },
    {
      id: 'help',
      title: 'Help & Support',
      subtitle: 'FAQs, Contact us',
      icon: HelpCircle,
      iconBg: 'bg-emerald-100',
      iconColor: 'text-emerald-600',
      action: () => toast.info('Help center coming soon!')
    }
  ];

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center">
        <div className="animate-pulse text-slate-400">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC] pb-32 max-w-md mx-auto">
      {/* Header */}
      <motion.header
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="sticky top-0 z-50 bg-[#F8FAFC]/90 backdrop-blur-xl border-b border-slate-100/50"
      >
        <div className="px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate('/customer')}
            data-testid="profile-back-button"
            className="w-10 h-10 flex items-center justify-center text-slate-600 hover:text-slate-800 rounded-xl hover:bg-slate-100 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div className="flex-1">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">My Profile</h1>
          </div>
        </div>
      </motion.header>

      <div className="px-6 py-6 space-y-6">
        {/* Profile Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white rounded-3xl p-6 shadow-[0_8px_30px_rgba(0,0,0,0.03)] border border-slate-100"
          data-testid="profile-card"
        >
          <div className="flex items-center gap-4">
            {/* Avatar */}
            <div className="w-16 h-16 bg-gradient-to-br from-slate-800 to-slate-900 rounded-2xl flex items-center justify-center shadow-lg">
              <span className="text-2xl font-bold text-white">
                {profile?.name?.charAt(0)?.toUpperCase() || 'U'}
              </span>
            </div>
            
            {/* Info */}
            <div className="flex-1">
              <h2 className="text-lg font-bold text-slate-800">{profile?.name || 'User'}</h2>
              <div className="flex items-center gap-1 text-sm text-slate-500 mt-0.5">
                <Phone className="w-3 h-3" />
                {profile?.phone || 'No phone'}
              </div>
            </div>
            
            <button
              onClick={() => navigate('/address')}
              data-testid="edit-profile-button"
              className="w-10 h-10 bg-slate-100 rounded-xl flex items-center justify-center text-slate-500 hover:bg-slate-200 transition-colors"
            >
              <Edit2 className="w-4 h-4" />
            </button>
          </div>

          {/* Shop ID Badge */}
          <div className="mt-4 pt-4 border-t border-slate-100 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Store className="w-4 h-4 text-slate-400" />
              <span className="text-sm text-slate-500">{shopInfo.name}</span>
            </div>
            <div className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-100 rounded-full">
              <Bookmark className="w-3 h-3 text-slate-600" />
              <span className="text-xs font-bold text-slate-700">{shopInfo.id}</span>
            </div>
          </div>
        </motion.div>

        {/* My Tanks Section */}
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          data-testid="my-tanks-section"
        >
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Droplet className="w-4 h-4 text-sky-500" />
              <h3 className="text-sm font-bold text-slate-700 uppercase tracking-wide">My Tanks</h3>
            </div>
            <Dialog open={showTankModal} onOpenChange={setShowTankModal}>
              <DialogTrigger asChild>
                <button
                  onClick={() => resetTankForm()}
                  data-testid="add-tank-button"
                  className="flex items-center gap-1 text-sm font-semibold text-sky-600 hover:text-sky-700"
                >
                  <Plus className="w-4 h-4" />
                  Add Tank
                </button>
              </DialogTrigger>
              <DialogContent className="max-w-sm mx-4 rounded-3xl">
                <DialogHeader>
                  <DialogTitle>{editingTank ? 'Edit Tank' : 'Add New Tank'}</DialogTitle>
                </DialogHeader>
                <div className="space-y-4 py-4">
                  <div className="space-y-2">
                    <Label>Tank Name *</Label>
                    <Input
                      placeholder="e.g., Living Room Tank"
                      value={tankForm.name}
                      onChange={(e) => setTankForm({ ...tankForm, name: e.target.value })}
                      data-testid="tank-name-input"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label>Size *</Label>
                      <Input
                        placeholder="e.g., 50 gallons"
                        value={tankForm.size}
                        onChange={(e) => setTankForm({ ...tankForm, size: e.target.value })}
                        data-testid="tank-size-input"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Age</Label>
                      <Input
                        placeholder="e.g., 2 years"
                        value={tankForm.age}
                        onChange={(e) => setTankForm({ ...tankForm, age: e.target.value })}
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label>Fish</Label>
                    <Input
                      placeholder="e.g., Guppies, Neon Tetras"
                      value={tankForm.fish}
                      onChange={(e) => setTankForm({ ...tankForm, fish: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Plants</Label>
                    <Input
                      placeholder="e.g., Java Fern, Anubias"
                      value={tankForm.plants}
                      onChange={(e) => setTankForm({ ...tankForm, plants: e.target.value })}
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label>Filter</Label>
                      <Input
                        placeholder="e.g., Canister"
                        value={tankForm.filter}
                        onChange={(e) => setTankForm({ ...tankForm, filter: e.target.value })}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Lights</Label>
                      <Input
                        placeholder="e.g., LED"
                        value={tankForm.lights}
                        onChange={(e) => setTankForm({ ...tankForm, lights: e.target.value })}
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label>Notes</Label>
                    <Input
                      placeholder="Any additional notes..."
                      value={tankForm.notes}
                      onChange={(e) => setTankForm({ ...tankForm, notes: e.target.value })}
                    />
                  </div>
                </div>
                <DialogFooter className="gap-2">
                  <DialogClose asChild>
                    <Button variant="outline" onClick={resetTankForm}>Cancel</Button>
                  </DialogClose>
                  <Button onClick={saveTank} data-testid="save-tank-button">
                    {editingTank ? 'Update' : 'Add Tank'}
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>

          {/* Tank Cards */}
          {tanks.length === 0 ? (
            <div className="bg-white rounded-2xl p-6 border border-slate-100 text-center">
              <div className="w-12 h-12 bg-slate-100 rounded-xl flex items-center justify-center mx-auto mb-3">
                <Droplet className="w-6 h-6 text-slate-300" />
              </div>
              <p className="text-sm text-slate-500">No tanks added yet</p>
              <p className="text-xs text-slate-400 mt-1">Add your aquariums to get personalized recommendations</p>
            </div>
          ) : (
            <div className="space-y-3">
              {tanks.map((tank, index) => (
                <motion.div
                  key={tank.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                  data-testid={`tank-card-${tank.id}`}
                  className="bg-white rounded-2xl p-4 border border-slate-100 relative"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-sky-100 rounded-xl flex items-center justify-center">
                        <Droplet className="w-5 h-5 text-sky-600" />
                      </div>
                      <div>
                        <h4 className="font-semibold text-slate-800">{tank.name}</h4>
                        <p className="text-xs text-slate-400">{tank.size}</p>
                      </div>
                    </div>
                    <div className="flex gap-1">
                      <button
                        onClick={() => openEditTank(tank)}
                        className="w-8 h-8 rounded-lg hover:bg-slate-100 flex items-center justify-center text-slate-400 hover:text-slate-600"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => deleteTank(tank.id)}
                        className="w-8 h-8 rounded-lg hover:bg-red-50 flex items-center justify-center text-slate-400 hover:text-red-500"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                  
                  {/* Tank Details */}
                  <div className="mt-3 flex flex-wrap gap-2">
                    {tank.fish && (
                      <span className="flex items-center gap-1 text-xs px-2 py-1 bg-orange-50 text-orange-700 rounded-full">
                        <Fish className="w-3 h-3" /> {tank.fish}
                      </span>
                    )}
                    {tank.plants && (
                      <span className="flex items-center gap-1 text-xs px-2 py-1 bg-emerald-50 text-emerald-700 rounded-full">
                        <Leaf className="w-3 h-3" /> {tank.plants}
                      </span>
                    )}
                    {tank.lights && (
                      <span className="flex items-center gap-1 text-xs px-2 py-1 bg-amber-50 text-amber-700 rounded-full">
                        <Zap className="w-3 h-3" /> {tank.lights}
                      </span>
                    )}
                    {tank.age && (
                      <span className="flex items-center gap-1 text-xs px-2 py-1 bg-slate-100 text-slate-600 rounded-full">
                        <Clock className="w-3 h-3" /> {tank.age}
                      </span>
                    )}
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.section>

        {/* Menu Items */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="space-y-2"
        >
          {menuItems.map((item, index) => (
            <button
              key={item.id}
              onClick={item.action}
              data-testid={`menu-${item.id}`}
              className="w-full bg-white rounded-2xl p-4 border border-slate-100 flex items-center gap-4 text-left hover:shadow-sm transition-all active:scale-[0.99]"
            >
              <div className={`w-11 h-11 ${item.iconBg} rounded-xl flex items-center justify-center`}>
                <item.icon className={`w-5 h-5 ${item.iconColor}`} />
              </div>
              <div className="flex-1">
                <h4 className="font-semibold text-slate-800">{item.title}</h4>
                <p className="text-xs text-slate-400">{item.subtitle}</p>
              </div>
              <ChevronRight className="w-5 h-5 text-slate-300" />
            </button>
          ))}
        </motion.div>

        {/* Logout Button */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
        >
          <button
            onClick={handleLogout}
            data-testid="logout-button"
            className="w-full flex items-center justify-center gap-2 py-4 text-red-500 font-semibold hover:bg-red-50 rounded-2xl transition-colors"
          >
            <LogOut className="w-5 h-5" />
            Log Out
          </button>
        </motion.div>
      </div>

      {/* Bottom Navigation */}
      <BottomNav />
    </div>
  );
};

export default CustomerProfilePage;
