/**
 * ShopDashboard V2 - Work Assignment Control Center
 * 
 * Features:
 * 1. Unified Work Queue (Bookings + Orders + AMC)
 * 2. Smart Merge Suggestions
 * 3. Staff Assignment Panel
 * 4. Daily Planner
 * 5. Dashboard KPIs
 * 6. Search & Filters
 */
import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import CommonHeader from '@/components/CommonHeader';
import { WorkItemCard, StaffAssignmentPanel, WorkItemTimeline, CustomerWorkspace } from '@/components/work';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Calendar } from '@/components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { toast } from 'sonner';
import { 
  LayoutDashboard, 
  Calendar as CalendarIcon,
  Clock,
  Search,
  Filter,
  RefreshCcw,
  AlertCircle,
  CheckCircle2,
  Users,
  MapPin,
  Merge,
  ChevronRight,
  ChevronLeft,
  Loader2,
  Package,
  Wrench,
  Star,
  TrendingUp,
  ListTodo,
  XCircle,
  Settings,
  UserPlus,
  Eye,
  Briefcase
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import { format } from 'date-fns';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const STATUS_TABS = [
  { value: 'all', label: 'All', icon: ListTodo },
  { value: 'pending_assignment', label: 'Unassigned', icon: AlertCircle },
  { value: 'assigned', label: 'Assigned', icon: Users },
  { value: 'in_progress', label: 'In Progress', icon: RefreshCcw },
  { value: 'completed', label: 'Completed', icon: CheckCircle2 },
  { value: 'review_pending', label: 'Reviews', icon: Star },
];

const PRIORITY_OPTIONS = [
  { value: 'all', label: 'All Priorities' },
  { value: 'urgent', label: '🔴 Urgent' },
  { value: 'high', label: '🟠 High' },
  { value: 'normal', label: '🔵 Normal' },
  { value: 'low', label: '⚪ Low' },
];

const ShopDashboard = () => {
  const { user, getAuthHeaders } = useAuth();
  const { currentShopId } = useShop();
  const navigate = useNavigate();
  
  // State
  const [isLoading, setIsLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [workItems, setWorkItems] = useState([]);
  const [mergeSuggestions, setMergeSuggestions] = useState([]);
  const [staffAvailability, setStaffAvailability] = useState([]);
  const [dailyPlannerData, setDailyPlannerData] = useState(null);
  const [kpis, setKpis] = useState({
    pending: 0,
    today: 0,
    assigned: 0,
    unassigned: 0,
    overdue: 0,
    reviews: 0
  });
  
  // Filters
  const [activeTab, setActiveTab] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [dateFilter, setDateFilter] = useState(null);
  const [viewMode, setViewMode] = useState('queue'); // 'queue' | 'planner'
  
  // Pagination
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const pageSize = 20;
  
  // Panels
  const [assignmentPanel, setAssignmentPanel] = useState({ open: false, workItem: null });
  const [timelinePanel, setTimelinePanel] = useState({ open: false, workItem: null });
  const [customerPanel, setCustomerPanel] = useState({ open: false, workItem: null });
  const [mergeDialog, setMergeDialog] = useState({ open: false, source: null, target: null });
  
  // Fetch data
  const fetchData = useCallback(async (showLoading = true) => {
    if (showLoading) setIsLoading(true);
    else setRefreshing(true);
    
    try {
      // Build query params
      const params = new URLSearchParams({
        page: page.toString(),
        page_size: pageSize.toString(),
        sort_by: 'schedule_date',
        sort_order: 'asc',
      });
      
      if (activeTab !== 'all') {
        params.set('status', activeTab);
      }
      
      if (priorityFilter !== 'all') {
        params.set('priority', priorityFilter);
      }
      
      if (dateFilter) {
        params.set('date', format(dateFilter, 'yyyy-MM-dd'));
      }
      
      if (searchQuery) {
        params.set('search', searchQuery);
      }
      
      // Fetch work items
      const workRes = await axios.get(`${API}/work-items?${params.toString()}`, {
        headers: getAuthHeaders()
      });
      
      setWorkItems(workRes.data.items || []);
      setTotalPages(workRes.data.total_pages || 1);
      setTotal(workRes.data.total || 0);
      
      // Fetch merge suggestions
      const mergeRes = await axios.get(`${API}/work-items/merge-suggestions`, {
        headers: getAuthHeaders()
      });
      setMergeSuggestions(mergeRes.data || []);
      
      // Fetch staff availability
      const staffRes = await axios.get(`${API}/staff/availability`, {
        headers: getAuthHeaders()
      });
      setStaffAvailability(staffRes.data.staff || []);
      
      // Fetch KPIs
      const today = format(new Date(), 'yyyy-MM-dd');
      const [allRes, todayRes, unassignedRes, overdueRes, reviewsRes] = await Promise.all([
        axios.get(`${API}/work-items?page_size=1`, { headers: getAuthHeaders() }),
        axios.get(`${API}/work-items?date=${today}&page_size=1`, { headers: getAuthHeaders() }),
        axios.get(`${API}/work-items?status=pending_assignment&page_size=1`, { headers: getAuthHeaders() }),
        axios.get(`${API}/work-items?status=in_progress&page_size=100`, { headers: getAuthHeaders() }),
        axios.get(`${API}/work-items?status=review_pending&page_size=1`, { headers: getAuthHeaders() }),
      ]);
      
      // Count overdue items
      const overdueCount = (overdueRes.data.items || []).filter(item => {
        if (!item.schedule_date) return false;
        return new Date(item.schedule_date) < new Date(today);
      }).length;
      
      setKpis({
        pending: allRes.data.total || 0,
        today: todayRes.data.total || 0,
        assigned: (allRes.data.total || 0) - (unassignedRes.data.total || 0),
        unassigned: unassignedRes.data.total || 0,
        overdue: overdueCount,
        reviews: reviewsRes.data.total || 0
      });
      
      // Fetch daily planner data
      if (viewMode === 'planner') {
        const plannerDate = dateFilter ? format(dateFilter, 'yyyy-MM-dd') : today;
        const plannerRes = await axios.get(`${API}/daily-planner?date=${plannerDate}`, {
          headers: getAuthHeaders()
        });
        setDailyPlannerData(plannerRes.data);
      }
      
    } catch (error) {
      console.error('Error fetching data:', error);
      toast.error('Failed to load dashboard data');
    }
    
    setIsLoading(false);
    setRefreshing(false);
  }, [page, activeTab, priorityFilter, dateFilter, searchQuery, viewMode, getAuthHeaders]);
  
  useEffect(() => {
    fetchData();
  }, [fetchData]);
  
  // Reset page on filter change
  useEffect(() => {
    setPage(1);
  }, [activeTab, priorityFilter, dateFilter, searchQuery]);
  
  // Handlers
  const handleAssign = (workItem) => {
    setAssignmentPanel({ open: true, workItem });
  };
  
  const handleViewTimeline = (workItem) => {
    setTimelinePanel({ open: true, workItem });
  };
  
  const handleViewDetails = (workItem) => {
    setCustomerPanel({ open: true, workItem });
  };
  
  const handleStatusChange = async (workItem, newStatus) => {
    try {
      await axios.patch(
        `${API}/work-items/${workItem.id}/status`,
        { status: newStatus, version: workItem.version },
        { headers: getAuthHeaders() }
      );
      toast.success(`Status updated to ${newStatus}`);
      fetchData(false);
    } catch (error) {
      if (error.response?.status === 409) {
        toast.error('Work item was modified. Refreshing...');
        fetchData(false);
      } else {
        toast.error(error.response?.data?.detail || 'Failed to update status');
      }
    }
  };
  
  const handleMerge = async (source, suggestion) => {
    if (suggestion) {
      setMergeDialog({
        open: true,
        source: source,
        target: { work_item_number: suggestion.target_work_item_number, id: suggestion.target_work_item_id }
      });
    } else {
      // Open merge selection dialog
      toast.info('Select a target work item to merge into');
    }
  };
  
  const executeMerge = async () => {
    try {
      await axios.post(
        `${API}/work-items/merge`,
        { source_id: mergeDialog.source.id, target_id: mergeDialog.target.id },
        { headers: getAuthHeaders() }
      );
      toast.success('Work items merged successfully');
      setMergeDialog({ open: false, source: null, target: null });
      fetchData(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to merge work items');
    }
  };
  
  const handleSplit = (workItem) => {
    toast.info('Split functionality coming soon');
  };
  
  const handleRefresh = () => {
    fetchData(false);
  };
  
  // Get merge suggestion for a work item
  const getMergeSuggestion = (workItemId) => {
    return mergeSuggestions.find(s => s.source_work_item_id === workItemId);
  };
  
  // Render KPI Cards
  const renderKPIs = () => (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
      <Card className="border-slate-200 bg-gradient-to-br from-slate-50 to-white">
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-500">Total Active</p>
              <p className="text-2xl font-bold text-slate-700">{kpis.pending}</p>
            </div>
            <ListTodo className="w-6 h-6 text-slate-400" />
          </div>
        </CardContent>
      </Card>
      
      <Card className="border-blue-200 bg-gradient-to-br from-blue-50 to-white">
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-blue-600">Today's Work</p>
              <p className="text-2xl font-bold text-blue-700">{kpis.today}</p>
            </div>
            <CalendarIcon className="w-6 h-6 text-blue-400" />
          </div>
        </CardContent>
      </Card>
      
      <Card className="border-emerald-200 bg-gradient-to-br from-emerald-50 to-white">
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-emerald-600">Assigned</p>
              <p className="text-2xl font-bold text-emerald-700">{kpis.assigned}</p>
            </div>
            <Users className="w-6 h-6 text-emerald-400" />
          </div>
        </CardContent>
      </Card>
      
      <Card className={`border-amber-200 ${kpis.unassigned > 0 ? 'bg-gradient-to-br from-amber-50 to-white' : ''}`}>
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-amber-600">Unassigned</p>
              <p className="text-2xl font-bold text-amber-700">{kpis.unassigned}</p>
            </div>
            <AlertCircle className={`w-6 h-6 ${kpis.unassigned > 0 ? 'text-amber-500 animate-pulse' : 'text-amber-400'}`} />
          </div>
        </CardContent>
      </Card>
      
      <Card className={`border-red-200 ${kpis.overdue > 0 ? 'bg-gradient-to-br from-red-50 to-white' : ''}`}>
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-red-600">Overdue</p>
              <p className="text-2xl font-bold text-red-700">{kpis.overdue}</p>
            </div>
            <Clock className={`w-6 h-6 ${kpis.overdue > 0 ? 'text-red-500' : 'text-red-400'}`} />
          </div>
        </CardContent>
      </Card>
      
      <Card className="border-purple-200 bg-gradient-to-br from-purple-50 to-white">
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-purple-600">Reviews Pending</p>
              <p className="text-2xl font-bold text-purple-700">{kpis.reviews}</p>
            </div>
            <Star className="w-6 h-6 text-purple-400" />
          </div>
        </CardContent>
      </Card>
    </div>
  );
  
  // Render Staff Availability
  const renderStaffAvailability = () => (
    <Card className="border-slate-200">
      <CardHeader className="py-3">
        <CardTitle className="text-sm flex items-center gap-2">
          <Users className="w-4 h-4 text-blue-600" />
          Staff Availability
        </CardTitle>
      </CardHeader>
      <CardContent className="py-0 pb-3">
        <div className="flex flex-wrap gap-2">
          {staffAvailability.slice(0, 6).map((staff) => (
            <div
              key={staff.staff_id}
              className="flex items-center gap-2 px-2 py-1 bg-slate-50 rounded-lg"
            >
              <div className={`w-2 h-2 rounded-full ${
                staff.status === 'free' ? 'bg-emerald-500' :
                staff.status === 'busy' ? 'bg-amber-500' :
                staff.status === 'fully_occupied' ? 'bg-red-500' : 'bg-slate-400'
              }`} />
              <span className="text-xs font-medium text-slate-700">{staff.staff_name}</span>
              <span className="text-xs text-slate-500">
                {staff.assigned_count}/{staff.max_daily_jobs}
              </span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
  
  // Render Daily Planner View
  const renderDailyPlanner = () => {
    if (!dailyPlannerData) return null;
    
    const { areas, summary } = dailyPlannerData;
    
    return (
      <div className="space-y-4">
        {/* Planner Summary */}
        <div className="flex items-center justify-between bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div>
            <h3 className="font-semibold text-blue-800">
              Daily Planner: {dateFilter ? format(dateFilter, 'MMM d, yyyy') : 'Today'}
            </h3>
            <p className="text-sm text-blue-600">
              {summary.total_work_items} work items • {summary.areas_count} areas
            </p>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-center">
              <div className="text-xl font-bold text-emerald-600">{summary.assigned}</div>
              <div className="text-xs text-slate-500">Assigned</div>
            </div>
            <div className="text-center">
              <div className="text-xl font-bold text-amber-600">{summary.pending_assignment}</div>
              <div className="text-xs text-slate-500">Pending</div>
            </div>
          </div>
        </div>
        
        {/* Areas */}
        {Object.keys(areas).length === 0 ? (
          <div className="text-center py-12 text-slate-500">
            <MapPin className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No work items for this date</p>
          </div>
        ) : (
          <div className="space-y-4">
            {Object.entries(areas).map(([area, items]) => (
              <Card key={area} className="border-slate-200">
                <CardHeader className="py-3 bg-slate-50">
                  <CardTitle className="text-sm flex items-center justify-between">
                    <span className="flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-slate-500" />
                      {area}
                    </span>
                    <Badge variant="outline">{items.length} items</Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent className="py-3 space-y-3">
                  {items.map((item) => (
                    <WorkItemCard
                      key={item.id}
                      workItem={item}
                      mode="shop"
                      compact
                      onAssign={handleAssign}
                      onStatusChange={handleStatusChange}
                      onViewTimeline={handleViewTimeline}
                      onViewDetails={handleViewDetails}
                      onMerge={handleMerge}
                      onSplit={handleSplit}
                      showMergeSuggestion={!!getMergeSuggestion(item.id)}
                      mergeSuggestion={getMergeSuggestion(item.id)}
                    />
                  ))}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    );
  };
  
  // Render Work Queue View
  const renderWorkQueue = () => (
    <div className="space-y-4">
      {/* Merge Suggestions Banner */}
      {mergeSuggestions.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-center gap-2 text-blue-700 font-medium">
            <Merge className="w-5 h-5" />
            <span>{mergeSuggestions.length} Merge Suggestion{mergeSuggestions.length > 1 ? 's' : ''}</span>
          </div>
          <p className="text-sm text-blue-600 mt-1">
            Same customer with multiple work items detected. Review and merge to optimize operations.
          </p>
        </div>
      )}
      
      {/* Work Items List */}
      {workItems.length === 0 ? (
        <div className="text-center py-12 text-slate-500 bg-white rounded-lg border">
          <ListTodo className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p className="font-medium">No work items found</p>
          <p className="text-sm">Try adjusting your filters</p>
        </div>
      ) : (
        <>
          <div className="space-y-3">
            {workItems.map((item) => (
              <WorkItemCard
                key={item.id}
                workItem={item}
                mode="shop"
                onAssign={handleAssign}
                onStatusChange={handleStatusChange}
                onViewTimeline={handleViewTimeline}
                onViewDetails={handleViewDetails}
                onMerge={handleMerge}
                onSplit={handleSplit}
                showMergeSuggestion={!!getMergeSuggestion(item.id)}
                mergeSuggestion={getMergeSuggestion(item.id)}
              />
            ))}
          </div>
          
          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between border-t pt-4 mt-4">
              <p className="text-sm text-slate-500">
                Showing {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, total)} of {total}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage(p => p - 1)}
                >
                  <ChevronLeft className="w-4 h-4 mr-1" />
                  Previous
                </Button>
                <span className="text-sm text-slate-600">
                  Page {page} of {totalPages}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage(p => p + 1)}
                >
                  Next
                  <ChevronRight className="w-4 h-4 ml-1" />
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
        <span className="ml-3 text-slate-600">Loading dashboard...</span>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-blue-50/30" data-testid="shop-dashboard">
      <CommonHeader title="Work Assignment Center" subtitle="Manage all work items" />
      
      {/* Quick Navigation to Business Hub */}
      <div className="max-w-7xl mx-auto px-4 md:px-6 pt-4">
        <Button
          variant="outline"
          className="bg-white/80 hover:bg-white border-emerald-200 text-emerald-700 hover:text-emerald-800"
          onClick={() => navigate('/shop/business')}
          data-testid="nav-business-hub"
        >
          <Briefcase className="w-4 h-4 mr-2" />
          Business Hub
          <ChevronRight className="w-4 h-4 ml-1" />
        </Button>
      </div>
      
      <div className="max-w-7xl mx-auto p-4 md:p-6 space-y-6">
        {/* KPIs */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          {renderKPIs()}
        </motion.div>
        
        {/* Staff Availability */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          {renderStaffAvailability()}
        </motion.div>
        
        {/* Filters & Actions Bar */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white rounded-lg border border-slate-200 p-4"
        >
          <div className="flex flex-col md:flex-row gap-4">
            {/* Search */}
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
              <Input
                placeholder="Search by ID, customer name, phone..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
                data-testid="work-search-input"
              />
            </div>
            
            {/* Priority Filter */}
            <Select value={priorityFilter} onValueChange={setPriorityFilter}>
              <SelectTrigger className="w-[180px]" data-testid="priority-filter">
                <SelectValue placeholder="Priority" />
              </SelectTrigger>
              <SelectContent>
                {PRIORITY_OPTIONS.map((opt) => (
                  <SelectItem key={opt.value} value={opt.value}>
                    {opt.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            
            {/* Date Filter */}
            <Popover>
              <PopoverTrigger asChild>
                <Button variant="outline" className="w-[180px] justify-start" data-testid="date-filter">
                  <CalendarIcon className="mr-2 h-4 w-4" />
                  {dateFilter ? format(dateFilter, 'MMM d, yyyy') : 'All Dates'}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-auto p-0" align="start">
                <Calendar
                  mode="single"
                  selected={dateFilter}
                  onSelect={setDateFilter}
                />
                {dateFilter && (
                  <div className="p-2 border-t">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="w-full"
                      onClick={() => setDateFilter(null)}
                    >
                      Clear Date
                    </Button>
                  </div>
                )}
              </PopoverContent>
            </Popover>
            
            {/* View Toggle */}
            <div className="flex items-center gap-1 bg-slate-100 rounded-lg p-1">
              <Button
                variant={viewMode === 'queue' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('queue')}
                data-testid="view-queue"
              >
                <ListTodo className="w-4 h-4 mr-1" />
                Queue
              </Button>
              <Button
                variant={viewMode === 'planner' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('planner')}
                data-testid="view-planner"
              >
                <MapPin className="w-4 h-4 mr-1" />
                Planner
              </Button>
            </div>
            
            {/* Refresh */}
            <Button
              variant="outline"
              size="icon"
              onClick={handleRefresh}
              disabled={refreshing}
              data-testid="refresh-btn"
            >
              <RefreshCcw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
            </Button>
            
            {/* Settings */}
            <Button
              variant="outline"
              size="icon"
              onClick={() => navigate('/admin/settings')}
            >
              <Settings className="w-4 h-4" />
            </Button>
          </div>
          
          {/* Status Tabs */}
          <div className="mt-4">
            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList className="grid w-full grid-cols-3 md:grid-cols-6 h-auto">
                {STATUS_TABS.map((tab) => {
                  const Icon = tab.icon;
                  return (
                    <TabsTrigger
                      key={tab.value}
                      value={tab.value}
                      className="data-[state=active]:bg-blue-100 data-[state=active]:text-blue-700"
                      data-testid={`tab-${tab.value}`}
                    >
                      <Icon className="w-4 h-4 mr-1" />
                      <span className="hidden sm:inline">{tab.label}</span>
                    </TabsTrigger>
                  );
                })}
              </TabsList>
            </Tabs>
          </div>
        </motion.div>
        
        {/* Main Content */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
        >
          {viewMode === 'planner' ? renderDailyPlanner() : renderWorkQueue()}
        </motion.div>
      </div>
      
      {/* Panels */}
      <StaffAssignmentPanel
        isOpen={assignmentPanel.open}
        onClose={() => setAssignmentPanel({ open: false, workItem: null })}
        workItem={assignmentPanel.workItem}
        getAuthHeaders={getAuthHeaders}
        onAssignmentComplete={() => fetchData(false)}
      />
      
      <WorkItemTimeline
        isOpen={timelinePanel.open}
        onClose={() => setTimelinePanel({ open: false, workItem: null })}
        workItem={timelinePanel.workItem}
        getAuthHeaders={getAuthHeaders}
      />
      
      <CustomerWorkspace
        isOpen={customerPanel.open}
        onClose={() => setCustomerPanel({ open: false, workItem: null })}
        workItem={customerPanel.workItem}
        getAuthHeaders={getAuthHeaders}
        shopId={currentShopId}
      />
      
      {/* Merge Confirmation Dialog */}
      <Dialog open={mergeDialog.open} onOpenChange={(open) => !open && setMergeDialog({ open: false, source: null, target: null })}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Merge className="w-5 h-5 text-blue-600" />
              Confirm Merge
            </DialogTitle>
            <DialogDescription>
              This will merge {mergeDialog.source?.work_item_number} into {mergeDialog.target?.work_item_number}.
              The source will be archived and all tasks will be moved to the target.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4">
            <div className="flex items-center justify-center gap-4">
              <div className="text-center p-4 bg-red-50 border border-red-200 rounded-lg">
                <div className="font-mono font-bold text-red-700">
                  {mergeDialog.source?.work_item_number}
                </div>
                <div className="text-xs text-red-600 mt-1">Will be archived</div>
              </div>
              <ChevronRight className="w-6 h-6 text-slate-400" />
              <div className="text-center p-4 bg-emerald-50 border border-emerald-200 rounded-lg">
                <div className="font-mono font-bold text-emerald-700">
                  {mergeDialog.target?.work_item_number}
                </div>
                <div className="text-xs text-emerald-600 mt-1">Will receive all tasks</div>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setMergeDialog({ open: false, source: null, target: null })}>
              Cancel
            </Button>
            <Button onClick={executeMerge} className="bg-blue-600 hover:bg-blue-700">
              <Merge className="w-4 h-4 mr-2" />
              Confirm Merge
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ShopDashboard;
