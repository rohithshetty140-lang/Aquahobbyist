/**
 * CustomerWorkspace - Simplified customer context per blueprint
 * 
 * Shows ONLY:
 * - Customer Name
 * - Selected Tank (linked to task)
 * - Tank Photo
 * - Tank Size
 * - Tank Type (Optional)
 * - Livestock (Optional)
 * - Customer Note (read-only for Owner)
 * - Shop Note (editable by Owner)
 * 
 * Does NOT show:
 * - Service History
 * - AMC History
 * - Timeline
 * - Analytics
 * - Unnecessary customer information
 */
import { useState, useEffect } from 'react';
import { 
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import {
  User,
  Phone,
  Fish,
  Droplets,
  Loader2,
  MessageSquare,
  Save,
  StickyNote
} from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const CustomerWorkspace = ({
  isOpen,
  onClose,
  workItem,
  getAuthHeaders,
  shopId
}) => {
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [tank, setTank] = useState(null);
  const [customerNote, setCustomerNote] = useState('');
  const [shopNote, setShopNote] = useState('');
  const [originalShopNote, setOriginalShopNote] = useState('');
  
  useEffect(() => {
    if (isOpen && workItem) {
      fetchTankData();
    }
  }, [isOpen, workItem]);
  
  const fetchTankData = async () => {
    setLoading(true);
    try {
      // Get the tank linked to this work item
      const tankId = workItem.tank_id;
      
      if (tankId) {
        // Fetch tank details
        const tankRes = await axios.get(
          `${API}/tanks/${tankId}`,
          { headers: getAuthHeaders() }
        );
        setTank(tankRes.data);
        setCustomerNote(tankRes.data.customer_note || '');
        
        // Fetch shop note for this tank+shop combination
        try {
          const noteRes = await axios.get(
            `${API}/tanks/${tankId}/shop-notes`,
            { 
              headers: {
                ...getAuthHeaders(),
                'X-Shop-Id': shopId
              }
            }
          );
          setShopNote(noteRes.data.shop_note || '');
          setOriginalShopNote(noteRes.data.shop_note || '');
        } catch (err) {
          // No shop note exists yet
          setShopNote('');
          setOriginalShopNote('');
        }
      }
    } catch (error) {
      console.error('Error fetching tank data:', error);
    }
    setLoading(false);
  };
  
  const handleSaveShopNote = async () => {
    if (shopNote === originalShopNote) return;
    
    setSaving(true);
    try {
      await axios.put(
        `${API}/tanks/${workItem.tank_id}/shop-notes`,
        { shop_note: shopNote },
        { 
          headers: {
            ...getAuthHeaders(),
            'X-Shop-Id': shopId,
            'Content-Type': 'application/json'
          }
        }
      );
      setOriginalShopNote(shopNote);
      toast.success('Shop note saved');
    } catch (error) {
      console.error('Error saving shop note:', error);
      toast.error('Failed to save shop note');
    }
    setSaving(false);
  };
  
  return (
    <Sheet open={isOpen} onOpenChange={onClose}>
      <SheetContent className="w-full sm:max-w-md" data-testid="customer-workspace">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <User className="w-5 h-5 text-blue-600" />
            Customer Workspace
          </SheetTitle>
        </SheetHeader>
        
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
            <span className="ml-2 text-slate-600">Loading...</span>
          </div>
        ) : (
          <div className="space-y-6 mt-6">
            {/* Customer Name & Phone */}
            <div className="bg-gradient-to-br from-blue-50 to-slate-50 border border-blue-100 rounded-lg p-4">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
                  <User className="w-6 h-6 text-blue-600" />
                </div>
                <div>
                  <h3 className="font-semibold text-lg text-slate-800" data-testid="customer-name">
                    {workItem?.customer_name || 'Unknown Customer'}
                  </h3>
                  <div className="flex items-center gap-2 text-sm text-slate-600">
                    <Phone className="w-4 h-4 text-slate-400" />
                    <a href={`tel:${workItem?.customer_phone}`} className="hover:text-blue-600">
                      {workItem?.customer_phone}
                    </a>
                  </div>
                </div>
              </div>
            </div>
            
            {/* Selected Tank */}
            {tank ? (
              <div className="bg-white border border-slate-200 rounded-lg overflow-hidden" data-testid="tank-details">
                {/* Tank Photo */}
                {tank.image_url ? (
                  <img 
                    src={tank.image_url} 
                    alt={tank.name}
                    className="w-full h-48 object-cover"
                    data-testid="tank-photo"
                  />
                ) : (
                  <div className="w-full h-32 bg-slate-100 flex items-center justify-center">
                    <Droplets className="w-12 h-12 text-slate-300" />
                  </div>
                )}
                
                <div className="p-4 space-y-3">
                  {/* Tank Name & Size */}
                  <div className="flex items-center justify-between">
                    <h4 className="font-semibold text-slate-800" data-testid="tank-name">
                      {tank.name || 'Unnamed Tank'}
                    </h4>
                    <Badge variant="outline" className="text-sm" data-testid="tank-size">
                      <Droplets className="w-3 h-3 mr-1" />
                      {tank.size || 'Unknown size'}
                    </Badge>
                  </div>
                  
                  {/* Tank Type */}
                  {tank.tank_type && (
                    <div className="text-sm text-slate-600" data-testid="tank-type">
                      <span className="font-medium">Type:</span> {tank.tank_type}
                    </div>
                  )}
                  
                  {/* Livestock */}
                  {(tank.fish || tank.livestock) && (
                    <div className="flex items-center gap-2 text-sm text-slate-600" data-testid="tank-livestock">
                      <Fish className="w-4 h-4 text-blue-500" />
                      <span>{tank.fish || tank.livestock}</span>
                    </div>
                  )}
                </div>
              </div>
            ) : workItem?.tank_id ? (
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-6 text-center">
                <Droplets className="w-8 h-8 mx-auto text-slate-400 mb-2" />
                <p className="text-slate-500">Tank details not available</p>
              </div>
            ) : (
              <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 text-center">
                <p className="text-amber-700 text-sm">No tank linked to this task</p>
              </div>
            )}
            
            {/* Customer Note (Read-Only for Owner) */}
            <div className="space-y-2">
              <Label className="flex items-center gap-2 text-slate-700">
                <MessageSquare className="w-4 h-4" />
                Customer Note
                <Badge variant="outline" className="text-xs ml-1">Read Only</Badge>
              </Label>
              <div 
                className="min-h-[80px] p-3 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-600"
                data-testid="customer-note"
              >
                {customerNote || <span className="text-slate-400 italic">No customer note</span>}
              </div>
            </div>
            
            {/* Shop Note (Editable by Owner) */}
            <div className="space-y-2">
              <Label className="flex items-center gap-2 text-slate-700">
                <StickyNote className="w-4 h-4" />
                Shop Note
                <Badge variant="outline" className="text-xs ml-1 bg-emerald-50 text-emerald-700">Editable</Badge>
              </Label>
              <Textarea
                value={shopNote}
                onChange={(e) => setShopNote(e.target.value)}
                placeholder="Add notes about this tank for your staff..."
                className="min-h-[100px]"
                data-testid="shop-note-input"
              />
              {shopNote !== originalShopNote && (
                <Button 
                  onClick={handleSaveShopNote}
                  disabled={saving}
                  className="w-full"
                  data-testid="save-shop-note-btn"
                >
                  {saving ? (
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                  ) : (
                    <Save className="w-4 h-4 mr-2" />
                  )}
                  Save Shop Note
                </Button>
              )}
            </div>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
};

export default CustomerWorkspace;
