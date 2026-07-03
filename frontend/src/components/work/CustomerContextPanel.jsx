/**
 * CustomerContextPanel - Display customer details, tanks, history
 */
import { useState, useEffect } from 'react';
import { 
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  User,
  Phone,
  MapPin,
  Mail,
  Fish,
  Droplets,
  Calendar,
  Package,
  RefreshCcw,
  Clock,
  CreditCard,
  CheckCircle2,
  AlertCircle,
  Image,
  Loader2,
  History
} from 'lucide-react';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const CustomerContextPanel = ({
  isOpen,
  onClose,
  workItem,
  getAuthHeaders,
}) => {
  const [loading, setLoading] = useState(false);
  const [customerData, setCustomerData] = useState(null);
  const [tanks, setTanks] = useState([]);
  const [recentWork, setRecentWork] = useState([]);
  const [pendingPayments, setPendingPayments] = useState([]);
  const [activeAmc, setActiveAmc] = useState([]);
  
  useEffect(() => {
    if (isOpen && workItem) {
      fetchCustomerData();
    }
  }, [isOpen, workItem]);
  
  const fetchCustomerData = async () => {
    setLoading(true);
    try {
      // Get customer profile
      const userRes = await axios.get(
        `${API}/admin/users`,
        { headers: getAuthHeaders() }
      );
      const users = userRes.data || [];
      const customer = users.find(u => u.id === workItem.customer_id);
      setCustomerData(customer);
      setTanks(customer?.tanks || []);
      
      // Get customer's work history
      const workRes = await axios.get(
        `${API}/work-items?customer_id=${workItem.customer_id}&page_size=10`,
        { headers: getAuthHeaders() }
      );
      setRecentWork(workRes.data.items || []);
      
      // Get customer's AMC status (from bookings)
      const amcRes = await axios.get(
        `${API}/admin/bookings`,
        { headers: getAuthHeaders() }
      );
      const bookings = amcRes.data || [];
      const customerBookings = bookings.filter(b => b.user_phone === workItem.customer_phone);
      const amcBookings = customerBookings.filter(b => b.is_amc);
      setActiveAmc(amcBookings.filter(b => b.status !== 'completed' && b.status !== 'cancelled'));
      
      // Check for pending payments (from orders)
      const ordersRes = await axios.get(
        `${API}/admin/orders`,
        { headers: getAuthHeaders() }
      );
      const orders = ordersRes.data || [];
      const customerOrders = orders.filter(o => o.user_phone === workItem.customer_phone);
      const pending = customerOrders.filter(o => o.payment_status === 'pending' && o.status !== 'cancelled');
      setPendingPayments(pending);
      
    } catch (error) {
      console.error('Error fetching customer data:', error);
    }
    setLoading(false);
  };
  
  return (
    <Sheet open={isOpen} onOpenChange={onClose}>
      <SheetContent className="w-full sm:max-w-lg">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <User className="w-5 h-5 text-blue-600" />
            Customer Details
          </SheetTitle>
          <SheetDescription>
            Complete context for {workItem?.customer_name}
          </SheetDescription>
        </SheetHeader>
        
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
            <span className="ml-2 text-slate-600">Loading customer data...</span>
          </div>
        ) : (
          <ScrollArea className="h-[calc(100vh-150px)] pr-4">
            <div className="space-y-6 mt-6">
              {/* Customer Info Card */}
              <div className="bg-gradient-to-br from-blue-50 to-slate-50 border border-blue-100 rounded-lg p-4">
                <div className="flex items-start gap-4">
                  <div className="w-14 h-14 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0">
                    <User className="w-7 h-7 text-blue-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-lg text-slate-800">
                      {workItem?.customer_name}
                    </h3>
                    <div className="mt-2 space-y-1.5">
                      <div className="flex items-center gap-2 text-sm text-slate-600">
                        <Phone className="w-4 h-4 text-slate-400" />
                        <a href={`tel:${workItem?.customer_phone}`} className="hover:text-blue-600">
                          {workItem?.customer_phone}
                        </a>
                      </div>
                      {workItem?.customer_address && (
                        <div className="flex items-start gap-2 text-sm text-slate-600">
                          <MapPin className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                          <span>{workItem.customer_address}</span>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>
              
              {/* Quick Stats */}
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-purple-50 border border-purple-100 rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-purple-700">
                    {recentWork.filter(w => w.status === 'completed').length}
                  </div>
                  <div className="text-xs text-purple-600">Completed Jobs</div>
                </div>
                <div className="bg-amber-50 border border-amber-100 rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-amber-700">
                    {activeAmc.length}
                  </div>
                  <div className="text-xs text-amber-600">Active AMC</div>
                </div>
                <div className="bg-red-50 border border-red-100 rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-red-700">
                    {pendingPayments.length}
                  </div>
                  <div className="text-xs text-red-600">Pending Payments</div>
                </div>
              </div>
              
              {/* Pending Payments Alert */}
              {pendingPayments.length > 0 && (
                <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                  <div className="flex items-center gap-2 text-red-700 font-medium">
                    <AlertCircle className="w-4 h-4" />
                    Pending Payments
                  </div>
                  <div className="mt-2 space-y-1">
                    {pendingPayments.slice(0, 3).map((order, idx) => (
                      <div key={idx} className="flex justify-between text-sm text-red-600">
                        <span>Order #{order.id?.slice(-6)}</span>
                        <span className="font-medium">₹{order.total}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              <Separator />
              
              {/* Tabs for detailed info */}
              <Tabs defaultValue="tanks" className="w-full">
                <TabsList className="grid w-full grid-cols-3">
                  <TabsTrigger value="tanks" className="text-xs">
                    <Fish className="w-3 h-3 mr-1" />
                    Tanks ({tanks.length})
                  </TabsTrigger>
                  <TabsTrigger value="history" className="text-xs">
                    <History className="w-3 h-3 mr-1" />
                    History
                  </TabsTrigger>
                  <TabsTrigger value="amc" className="text-xs">
                    <RefreshCcw className="w-3 h-3 mr-1" />
                    AMC
                  </TabsTrigger>
                </TabsList>
                
                {/* Tanks Tab */}
                <TabsContent value="tanks" className="mt-4">
                  {tanks.length === 0 ? (
                    <div className="text-center py-6 text-slate-500">
                      <Fish className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p>No tanks registered</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {tanks.map((tank, idx) => (
                        <div key={idx} className="bg-white border border-slate-200 rounded-lg p-3">
                          <div className="flex items-start gap-3">
                            {tank.image_url ? (
                              <img 
                                src={tank.image_url} 
                                alt={tank.name}
                                className="w-16 h-16 object-cover rounded-lg"
                              />
                            ) : (
                              <div className="w-16 h-16 bg-slate-100 rounded-lg flex items-center justify-center">
                                <Droplets className="w-6 h-6 text-slate-400" />
                              </div>
                            )}
                            <div className="flex-1 min-w-0">
                              <h4 className="font-medium text-slate-800">{tank.name}</h4>
                              <div className="mt-1 text-sm text-slate-600">
                                <span className="inline-flex items-center gap-1">
                                  <Droplets className="w-3 h-3" />
                                  {tank.size}
                                </span>
                              </div>
                              <div className="mt-1 flex flex-wrap gap-1">
                                {tank.fish && (
                                  <Badge variant="outline" className="text-xs">
                                    <Fish className="w-3 h-3 mr-1" />
                                    {tank.fish}
                                  </Badge>
                                )}
                                {tank.filter && (
                                  <Badge variant="outline" className="text-xs">
                                    Filter: {tank.filter}
                                  </Badge>
                                )}
                              </div>
                              {tank.notes && (
                                <p className="mt-2 text-xs text-slate-500 bg-slate-50 p-1.5 rounded">
                                  📝 {tank.notes}
                                </p>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </TabsContent>
                
                {/* History Tab */}
                <TabsContent value="history" className="mt-4">
                  {recentWork.length === 0 ? (
                    <div className="text-center py-6 text-slate-500">
                      <History className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p>No work history</p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {recentWork.slice(0, 5).map((work) => (
                        <div 
                          key={work.id}
                          className="flex items-center justify-between p-2 bg-slate-50 rounded-lg"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs text-slate-600">
                                {work.work_item_number}
                              </span>
                              <Badge className={
                                work.status === 'completed' ? 'bg-emerald-100 text-emerald-700' :
                                work.status === 'cancelled' ? 'bg-red-100 text-red-700' :
                                'bg-amber-100 text-amber-700'
                              }>
                                {work.status}
                              </Badge>
                            </div>
                            <div className="text-xs text-slate-500 mt-1">
                              {work.schedule_date}
                            </div>
                          </div>
                          <div className="text-xs text-slate-500">
                            {work.booking_ids?.length || 0}B + {work.order_ids?.length || 0}O
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </TabsContent>
                
                {/* AMC Tab */}
                <TabsContent value="amc" className="mt-4">
                  {activeAmc.length === 0 ? (
                    <div className="text-center py-6 text-slate-500">
                      <RefreshCcw className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p>No active AMC plans</p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {activeAmc.map((amc, idx) => (
                        <div 
                          key={idx}
                          className="bg-blue-50 border border-blue-200 rounded-lg p-3"
                        >
                          <div className="flex justify-between items-start">
                            <div>
                              <div className="font-medium text-blue-800">
                                {amc.service_type}
                              </div>
                              <div className="text-sm text-blue-600">
                                Visit {amc.visit_number} of {amc.total_visits}
                              </div>
                            </div>
                            <Badge className="bg-blue-100 text-blue-700">
                              {amc.status}
                            </Badge>
                          </div>
                          <div className="mt-2 flex items-center gap-2 text-xs text-blue-600">
                            <Calendar className="w-3 h-3" />
                            Scheduled: {amc.date}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </TabsContent>
              </Tabs>
            </div>
          </ScrollArea>
        )}
      </SheetContent>
    </Sheet>
  );
};

export default CustomerContextPanel;
