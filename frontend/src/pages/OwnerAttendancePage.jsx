import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { useShop } from '@/context/ShopContext';
import CommonHeader from '@/components/CommonHeader';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Calendar } from '@/components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { toast } from 'sonner';
import { 
  ArrowLeft,
  Calendar as CalendarIcon,
  Clock,
  Users,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Loader2,
  ChevronDown,
  LogIn,
  LogOut,
  Timer,
  TrendingUp,
  RefreshCcw
} from 'lucide-react';
import axios from 'axios';
import { format, startOfMonth, endOfMonth, subDays } from 'date-fns';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Attendance Status Badge Component
const AttendanceStatusBadge = ({ status }) => {
  const statusConfig = {
    present: { label: 'Present', className: 'bg-emerald-100 text-emerald-700' },
    absent: { label: 'Absent', className: 'bg-red-100 text-red-700' },
    half_day: { label: 'Half Day', className: 'bg-amber-100 text-amber-700' },
    late: { label: 'Late', className: 'bg-orange-100 text-orange-700' },
    auto_checkout: { label: 'Auto Checkout', className: 'bg-purple-100 text-purple-700' }
  };
  
  const config = statusConfig[status] || { label: status, className: 'bg-slate-100 text-slate-700' };
  
  return (
    <Badge className={config.className} data-testid={`status-badge-${status}`}>
      {config.label}
    </Badge>
  );
};

// Staff Attendance Card
const StaffAttendanceCard = ({ record, shopTimezone, onViewDetails }) => {
  const formatTime = (isoString) => {
    if (!isoString) return '--:--';
    try {
      return new Date(isoString).toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: true,
        timeZone: shopTimezone || 'Asia/Kolkata'
      });
    } catch {
      return '--:--';
    }
  };
  
  const formatMinutes = (minutes) => {
    if (!minutes || minutes < 0) return '0h 0m';
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return `${hours}h ${mins}m`;
  };
  
  const getStatus = () => {
    if (record.auto_checkout) return 'auto_checkout';
    // Simple logic: < 4 hours = half day
    if (record.total_minutes && record.total_minutes < 240) return 'half_day';
    return 'present';
  };
  
  return (
    <Card 
      className="hover:shadow-md transition-shadow cursor-pointer bg-white"
      onClick={() => onViewDetails(record)}
      data-testid={`staff-attendance-${record.staff_id}`}
    >
      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
              <span className="text-sm font-bold text-blue-700">
                {record.staff_name?.charAt(0)?.toUpperCase() || '?'}
              </span>
            </div>
            <div>
              <h3 className="font-semibold text-slate-900">{record.staff_name || 'Unknown Staff'}</h3>
              <p className="text-xs text-slate-500">{record.staff_phone || ''}</p>
            </div>
          </div>
          <AttendanceStatusBadge status={getStatus()} />
        </div>
        
        <div className="mt-3 grid grid-cols-3 gap-2 text-center">
          <div className="bg-slate-50 rounded-lg p-2">
            <LogIn className="w-4 h-4 mx-auto text-emerald-600 mb-1" />
            <p className="text-xs text-slate-500">In</p>
            <p className="text-sm font-semibold">{formatTime(record.first_check_in)}</p>
          </div>
          <div className="bg-slate-50 rounded-lg p-2">
            <LogOut className="w-4 h-4 mx-auto text-red-500 mb-1" />
            <p className="text-xs text-slate-500">Out</p>
            <p className="text-sm font-semibold">{formatTime(record.last_check_out)}</p>
          </div>
          <div className="bg-slate-50 rounded-lg p-2">
            <Timer className="w-4 h-4 mx-auto text-blue-600 mb-1" />
            <p className="text-xs text-slate-500">Hours</p>
            <p className="text-sm font-semibold">{formatMinutes(record.total_minutes)}</p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

// Summary Stats Component
const AttendanceSummary = ({ stats }) => {
  return (
    <div className="grid grid-cols-4 gap-2 mb-4">
      <Card className="bg-emerald-50 border-emerald-200">
        <CardContent className="p-3 text-center">
          <CheckCircle2 className="w-5 h-5 mx-auto text-emerald-600 mb-1" />
          <p className="text-lg font-bold text-emerald-700">{stats.present || 0}</p>
          <p className="text-xs text-emerald-600">Present</p>
        </CardContent>
      </Card>
      <Card className="bg-red-50 border-red-200">
        <CardContent className="p-3 text-center">
          <XCircle className="w-5 h-5 mx-auto text-red-500 mb-1" />
          <p className="text-lg font-bold text-red-700">{stats.absent || 0}</p>
          <p className="text-xs text-red-600">Absent</p>
        </CardContent>
      </Card>
      <Card className="bg-amber-50 border-amber-200">
        <CardContent className="p-3 text-center">
          <AlertCircle className="w-5 h-5 mx-auto text-amber-500 mb-1" />
          <p className="text-lg font-bold text-amber-700">{stats.half_day || 0}</p>
          <p className="text-xs text-amber-600">Half Day</p>
        </CardContent>
      </Card>
      <Card className="bg-orange-50 border-orange-200">
        <CardContent className="p-3 text-center">
          <Clock className="w-5 h-5 mx-auto text-orange-500 mb-1" />
          <p className="text-lg font-bold text-orange-700">{stats.late || 0}</p>
          <p className="text-xs text-orange-600">Late</p>
        </CardContent>
      </Card>
    </div>
  );
};

const OwnerAttendancePage = () => {
  const navigate = useNavigate();
  const { getAuthHeaders } = useAuth();
  const { currentShopId } = useShop();
  
  const [isLoading, setIsLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [attendanceRecords, setAttendanceRecords] = useState([]);
  const [staffList, setStaffList] = useState([]);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [shopTimezone, setShopTimezone] = useState('Asia/Kolkata');
  const [calendarOpen, setCalendarOpen] = useState(false);
  
  // Stats
  const [stats, setStats] = useState({
    present: 0,
    absent: 0,
    half_day: 0,
    late: 0,
    total_staff: 0,
    total_hours: 0
  });
  
  // Fetch staff list
  const fetchStaff = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/staff`, {
        headers: {
          ...getAuthHeaders(),
          'X-Shop-Id': currentShopId
        }
      });
      setStaffList(response.data.staff || []);
    } catch (err) {
      console.error('Failed to fetch staff:', err);
    }
  }, [getAuthHeaders, currentShopId]);
  
  useEffect(() => {
    if (currentShopId) {
      fetchStaff();
    }
  }, [fetchStaff, currentShopId]);
  
  // Fetch attendance for selected date
  const fetchAttendance = useCallback(async () => {
    if (!currentShopId) return;
    
    setRefreshing(true);
    try {
      const dateStr = format(selectedDate, 'yyyy-MM-dd');
      const response = await axios.get(`${API}/attendance`, {
        headers: {
          ...getAuthHeaders(),
          'X-Shop-Id': currentShopId
        },
        params: {
          date: dateStr
        }
      });
      
      const records = response.data.records || [];
      setAttendanceRecords(records);
      setShopTimezone(response.data.shop_timezone || 'Asia/Kolkata');
      
      // Calculate stats
      let present = 0, absent = 0, halfDay = 0, late = 0, totalMinutes = 0;
      const totalStaff = staffList.filter(s => s.status === 'active').length;
      
      records.forEach(record => {
        // Every record in the response has attendance
        const mins = record.total_minutes || 0;
        if (mins < 240) { // Less than 4 hours
          halfDay++;
        } else {
          present++;
        }
        totalMinutes += mins;
        // Late check-in logic could be added here based on shop config
      });
      
      // Absent = active staff - those who have records
      const staffWithAttendance = new Set(records.map(r => r.staff_id));
      absent = staffList.filter(s => s.status === 'active' && !staffWithAttendance.has(s.staff_id)).length;
      
      setStats({
        present,
        absent,
        half_day: halfDay,
        late,
        total_staff: totalStaff,
        total_hours: Math.round(totalMinutes / 60)
      });
      
    } catch (err) {
      console.error('Failed to fetch attendance:', err);
      // Don't show error toast for empty results
      if (err.response?.status !== 404) {
        toast.error('Failed to load attendance data');
      }
      setAttendanceRecords([]);
    } finally {
      setRefreshing(false);
      setIsLoading(false);
    }
  }, [getAuthHeaders, currentShopId, selectedDate, staffList]);
  
  useEffect(() => {
    if (currentShopId) {
      fetchAttendance();
    }
  }, [fetchAttendance, selectedDate, currentShopId]);
  
  const handleViewDetails = (record) => {
    // Could navigate to detailed view or open a modal
    toast.info(`${record.staff_name}: ${record.total_minutes || 0} minutes worked`);
  };
  
  const handleRefresh = () => {
    fetchAttendance();
  };
  
  const navigateDate = (direction) => {
    const newDate = new Date(selectedDate);
    newDate.setDate(newDate.getDate() + direction);
    setSelectedDate(newDate);
  };
  
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900" data-testid="owner-attendance-page">
      <CommonHeader title="Staff Attendance" showBack backPath="/shop/business" />
      
      <div className="max-w-4xl mx-auto p-4 space-y-4">
        {/* Date Selector */}
        <Card className="bg-slate-800/50 border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <Button
                variant="ghost"
                size="icon"
                onClick={() => navigateDate(-1)}
                className="text-slate-300 hover:text-white hover:bg-slate-700"
                data-testid="prev-date-btn"
              >
                <ArrowLeft className="w-5 h-5" />
              </Button>
              
              <Popover open={calendarOpen} onOpenChange={setCalendarOpen}>
                <PopoverTrigger asChild>
                  <Button
                    variant="outline"
                    className="bg-slate-700 border-slate-600 text-white hover:bg-slate-600"
                    data-testid="date-picker-btn"
                  >
                    <CalendarIcon className="w-4 h-4 mr-2" />
                    {format(selectedDate, 'EEEE, MMMM d, yyyy')}
                    <ChevronDown className="w-4 h-4 ml-2" />
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0" align="center">
                  <Calendar
                    mode="single"
                    selected={selectedDate}
                    onSelect={(date) => {
                      if (date) {
                        setSelectedDate(date);
                        setCalendarOpen(false);
                      }
                    }}
                    disabled={(date) => date > new Date()}
                    initialFocus
                  />
                </PopoverContent>
              </Popover>
              
              <Button
                variant="ghost"
                size="icon"
                onClick={() => navigateDate(1)}
                disabled={format(selectedDate, 'yyyy-MM-dd') === format(new Date(), 'yyyy-MM-dd')}
                className="text-slate-300 hover:text-white hover:bg-slate-700"
                data-testid="next-date-btn"
              >
                <ArrowLeft className="w-5 h-5 rotate-180" />
              </Button>
            </div>
          </CardContent>
        </Card>
        
        {/* Summary Stats */}
        <AttendanceSummary stats={stats} />
        
        {/* Refresh Button */}
        <div className="flex justify-end">
          <Button
            variant="outline"
            size="sm"
            onClick={handleRefresh}
            disabled={refreshing}
            className="bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-700"
            data-testid="refresh-btn"
          >
            {refreshing ? (
              <Loader2 className="w-4 h-4 animate-spin mr-2" />
            ) : (
              <RefreshCcw className="w-4 h-4 mr-2" />
            )}
            Refresh
          </Button>
        </div>
        
        {/* Staff Attendance List */}
        {isLoading ? (
          <div className="space-y-3">
            {[1, 2, 3].map(i => (
              <Skeleton key={i} className="h-32 w-full bg-slate-700" />
            ))}
          </div>
        ) : attendanceRecords.length === 0 ? (
          <Card className="bg-slate-800/50 border-slate-700">
            <CardContent className="py-12 text-center">
              <Users className="w-12 h-12 mx-auto text-slate-500 mb-3" />
              <p className="text-slate-400">No attendance records for this date</p>
              <p className="text-sm text-slate-500 mt-1">Staff attendance will appear here once they check in</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {attendanceRecords.map((record) => (
              <StaffAttendanceCard
                key={record.staff_id || record.id}
                record={record}
                shopTimezone={shopTimezone}
                onViewDetails={handleViewDetails}
              />
            ))}
          </div>
        )}
        
        {/* Total Hours Summary */}
        {stats.total_hours > 0 && (
          <Card className="bg-blue-900/30 border-blue-700">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <TrendingUp className="w-5 h-5 text-blue-400" />
                  <span className="text-blue-200">Total Working Hours</span>
                </div>
                <span className="text-xl font-bold text-blue-100">{stats.total_hours}h</span>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
};

export default OwnerAttendancePage;
