/**
 * WorkItemCard - Reusable component for displaying work items
 * 
 * Used in:
 * - Shop Dashboard (full actions)
 * - Staff Dashboard (limited actions)
 * - Super Admin Dashboard (read-only)
 * 
 * Props:
 * - workItem: Work item data object
 * - mode: 'shop' | 'staff' | 'admin' (controls available actions)
 * - onAssign: Callback when staff assignment requested
 * - onStatusChange: Callback when status change requested
 * - onMerge: Callback when merge requested
 * - onSplit: Callback when split requested
 * - onViewTimeline: Callback to view timeline
 * - onRefresh: Callback to refresh data
 * - compact: boolean - Show compact view
 */
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  User,
  Phone,
  MapPin,
  Calendar,
  Clock,
  Package,
  Wrench,
  RefreshCcw,
  UserPlus,
  Users,
  ChevronDown,
  ChevronRight,
  MoreVertical,
  Merge,
  Split,
  History,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Truck,
  Fish,
  Droplets,
  Star,
  FileText,
  Eye
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

// Status configuration
const STATUS_CONFIG = {
  created: { label: 'Created', color: 'bg-slate-100 text-slate-700', icon: FileText },
  pending_assignment: { label: 'Pending Assignment', color: 'bg-amber-100 text-amber-700', icon: AlertCircle },
  assigned: { label: 'Assigned', color: 'bg-blue-100 text-blue-700', icon: UserPlus },
  confirmed: { label: 'Confirmed', color: 'bg-sky-100 text-sky-700', icon: CheckCircle2 },
  in_progress: { label: 'In Progress', color: 'bg-purple-100 text-purple-700', icon: RefreshCcw },
  waiting_customer: { label: 'Waiting Customer', color: 'bg-orange-100 text-orange-700', icon: Clock },
  completed: { label: 'Completed', color: 'bg-emerald-100 text-emerald-700', icon: CheckCircle2 },
  review_pending: { label: 'Review Pending', color: 'bg-yellow-100 text-yellow-700', icon: Star },
  closed: { label: 'Closed', color: 'bg-slate-200 text-slate-600', icon: CheckCircle2 },
  cancelled: { label: 'Cancelled', color: 'bg-red-100 text-red-700', icon: XCircle },
};

const PRIORITY_CONFIG = {
  low: { label: 'Low', color: 'bg-slate-100 text-slate-600' },
  normal: { label: 'Normal', color: 'bg-blue-100 text-blue-600' },
  high: { label: 'High', color: 'bg-orange-100 text-orange-600' },
  urgent: { label: 'Urgent', color: 'bg-red-100 text-red-600 animate-pulse' },
};

const TASK_ICONS = {
  booking: { icon: Wrench, color: 'text-purple-600', bg: 'bg-purple-100' },
  order: { icon: Package, color: 'text-emerald-600', bg: 'bg-emerald-100' },
  amc_visit: { icon: RefreshCcw, color: 'text-blue-600', bg: 'bg-blue-100' },
  delivery: { icon: Truck, color: 'text-amber-600', bg: 'bg-amber-100' },
};

const STAFF_ROLE_COLORS = {
  service: 'bg-purple-100 text-purple-700',
  delivery: 'bg-emerald-100 text-emerald-700',
  both: 'bg-blue-100 text-blue-700',
  helper: 'bg-amber-100 text-amber-700',
  supervisor: 'bg-slate-100 text-slate-700',
};

export const WorkItemCard = ({
  workItem,
  mode = 'shop', // 'shop' | 'staff' | 'admin'
  onAssign,
  onStatusChange,
  onMerge,
  onSplit,
  onViewTimeline,
  onViewDetails,
  onRefresh,
  compact = false,
  showMergeSuggestion = false,
  mergeSuggestion = null,
}) => {
  const [isExpanded, setIsExpanded] = useState(!compact);
  
  if (!workItem) return null;
  
  const statusConfig = STATUS_CONFIG[workItem.status] || STATUS_CONFIG.created;
  const priorityConfig = PRIORITY_CONFIG[workItem.priority] || PRIORITY_CONFIG.normal;
  const StatusIcon = statusConfig.icon;
  
  const taskCount = {
    bookings: workItem.booking_ids?.length || 0,
    orders: workItem.order_ids?.length || 0,
    amc: workItem.amc_visit_ids?.length || 0,
  };
  const totalTasks = taskCount.bookings + taskCount.orders + taskCount.amc;
  
  const staffCount = workItem.staff_assignments?.length || 0;
  
  // Check if overdue
  const isOverdue = workItem.schedule_date && 
    new Date(workItem.schedule_date) < new Date() && 
    !['completed', 'closed', 'cancelled'].includes(workItem.status);
  
  return (
    <Card 
      className={`relative overflow-hidden transition-all hover:shadow-md ${
        isOverdue ? 'border-red-300 bg-red-50/30' : 'border-slate-200'
      } ${workItem.priority === 'urgent' ? 'ring-2 ring-red-300' : ''}`}
      data-testid={`work-item-card-${workItem.work_item_number}`}
    >
      {/* Priority indicator stripe */}
      <div className={`absolute left-0 top-0 bottom-0 w-1 ${
        workItem.priority === 'urgent' ? 'bg-red-500' :
        workItem.priority === 'high' ? 'bg-orange-500' :
        workItem.priority === 'normal' ? 'bg-blue-500' : 'bg-slate-300'
      }`} />
      
      <CardHeader className="pb-2 pl-4">
        <div className="flex items-start justify-between gap-2">
          {/* Work Item Number & Status */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono font-bold text-slate-800 text-sm">
                {workItem.work_item_number}
              </span>
              <Badge className={statusConfig.color}>
                <StatusIcon className="w-3 h-3 mr-1" />
                {statusConfig.label}
              </Badge>
              {workItem.priority !== 'normal' && (
                <Badge className={priorityConfig.color}>
                  {priorityConfig.label}
                </Badge>
              )}
              {isOverdue && (
                <Badge className="bg-red-500 text-white">
                  <AlertCircle className="w-3 h-3 mr-1" />
                  Overdue
                </Badge>
              )}
            </div>
            
            {/* Customer Info */}
            <div className="mt-2 flex items-center gap-3 text-sm">
              <div className="flex items-center gap-1 text-slate-700 font-medium">
                <User className="w-4 h-4 text-slate-500" />
                {workItem.customer_name}
              </div>
              <div className="flex items-center gap-1 text-slate-500">
                <Phone className="w-3 h-3" />
                {workItem.customer_phone}
              </div>
            </div>
          </div>
          
          {/* Actions Menu */}
          {mode !== 'admin' && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                  <MoreVertical className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                {onViewDetails && (
                  <DropdownMenuItem onClick={() => onViewDetails(workItem)}>
                    <Eye className="w-4 h-4 mr-2" />
                    View Details
                  </DropdownMenuItem>
                )}
                {onViewTimeline && (
                  <DropdownMenuItem onClick={() => onViewTimeline(workItem)}>
                    <History className="w-4 h-4 mr-2" />
                    View Timeline
                  </DropdownMenuItem>
                )}
                {mode === 'shop' && (
                  <>
                    <DropdownMenuSeparator />
                    {onAssign && (
                      <DropdownMenuItem onClick={() => onAssign(workItem)}>
                        <UserPlus className="w-4 h-4 mr-2" />
                        Assign Staff
                      </DropdownMenuItem>
                    )}
                    {onMerge && (
                      <DropdownMenuItem onClick={() => onMerge(workItem)}>
                        <Merge className="w-4 h-4 mr-2" />
                        Merge Work Items
                      </DropdownMenuItem>
                    )}
                    {onSplit && totalTasks > 1 && (
                      <DropdownMenuItem onClick={() => onSplit(workItem)}>
                        <Split className="w-4 h-4 mr-2" />
                        Split Work Item
                      </DropdownMenuItem>
                    )}
                  </>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          )}
          
          {/* Expand/Collapse for compact mode */}
          {compact && (
            <Button
              variant="ghost"
              size="sm"
              className="h-8 w-8 p-0"
              onClick={() => setIsExpanded(!isExpanded)}
            >
              <ChevronDown className={`h-4 w-4 transition-transform ${isExpanded ? 'rotate-180' : ''}`} />
            </Button>
          )}
        </div>
      </CardHeader>
      
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={compact ? { height: 0, opacity: 0 } : false}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <CardContent className="pt-0 pl-4 space-y-3">
              {/* Schedule & Location */}
              <div className="flex flex-wrap items-center gap-3 text-sm text-slate-600">
                {workItem.schedule_date && (
                  <div className="flex items-center gap-1">
                    <Calendar className={`w-4 h-4 ${isOverdue ? 'text-red-500' : 'text-slate-400'}`} />
                    <span className={isOverdue ? 'text-red-600 font-medium' : ''}>
                      {workItem.schedule_date}
                    </span>
                    {workItem.time_slot && (
                      <>
                        <Clock className="w-3 h-3 ml-1 text-slate-400" />
                        <span>{workItem.time_slot}</span>
                      </>
                    )}
                  </div>
                )}
                {workItem.customer_address && (
                  <div className="flex items-center gap-1 truncate max-w-[200px]">
                    <MapPin className="w-4 h-4 text-slate-400 flex-shrink-0" />
                    <span className="truncate" title={workItem.customer_address}>
                      {workItem.customer_address}
                    </span>
                  </div>
                )}
              </div>
              
              {/* Tasks Summary */}
              <div className="flex flex-wrap gap-2">
                {taskCount.bookings > 0 && (
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger>
                        <div className={`flex items-center gap-1 px-2 py-1 rounded-md ${TASK_ICONS.booking.bg}`}>
                          <Wrench className={`w-3.5 h-3.5 ${TASK_ICONS.booking.color}`} />
                          <span className={`text-xs font-medium ${TASK_ICONS.booking.color}`}>
                            {taskCount.bookings} Booking{taskCount.bookings > 1 ? 's' : ''}
                          </span>
                        </div>
                      </TooltipTrigger>
                      <TooltipContent>Service bookings</TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                )}
                {taskCount.orders > 0 && (
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger>
                        <div className={`flex items-center gap-1 px-2 py-1 rounded-md ${TASK_ICONS.order.bg}`}>
                          <Package className={`w-3.5 h-3.5 ${TASK_ICONS.order.color}`} />
                          <span className={`text-xs font-medium ${TASK_ICONS.order.color}`}>
                            {taskCount.orders} Order{taskCount.orders > 1 ? 's' : ''}
                          </span>
                        </div>
                      </TooltipTrigger>
                      <TooltipContent>Product orders for delivery</TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                )}
                {taskCount.amc > 0 && (
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger>
                        <div className={`flex items-center gap-1 px-2 py-1 rounded-md ${TASK_ICONS.amc_visit.bg}`}>
                          <RefreshCcw className={`w-3.5 h-3.5 ${TASK_ICONS.amc_visit.color}`} />
                          <span className={`text-xs font-medium ${TASK_ICONS.amc_visit.color}`}>
                            {taskCount.amc} AMC Visit{taskCount.amc > 1 ? 's' : ''}
                          </span>
                        </div>
                      </TooltipTrigger>
                      <TooltipContent>AMC maintenance visits</TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                )}
              </div>
              
              {/* Staff Assignments */}
              {staffCount > 0 ? (
                <div className="flex flex-wrap items-center gap-2">
                  <Users className="w-4 h-4 text-slate-400" />
                  {workItem.staff_assignments.map((staff, idx) => (
                    <Badge 
                      key={staff.staff_id || idx} 
                      className={STAFF_ROLE_COLORS[staff.role] || STAFF_ROLE_COLORS.service}
                    >
                      {staff.staff_name}
                      <span className="ml-1 opacity-70">({staff.role})</span>
                    </Badge>
                  ))}
                </div>
              ) : (
                <div className="flex items-center gap-2 text-amber-600 text-sm">
                  <AlertCircle className="w-4 h-4" />
                  <span>No staff assigned</span>
                  {mode === 'shop' && onAssign && (
                    <Button 
                      variant="outline" 
                      size="sm" 
                      className="h-6 text-xs ml-2"
                      onClick={() => onAssign(workItem)}
                    >
                      <UserPlus className="w-3 h-3 mr-1" />
                      Assign
                    </Button>
                  )}
                </div>
              )}
              
              {/* Merge Suggestion */}
              {showMergeSuggestion && mergeSuggestion && (
                <div className="flex items-center gap-2 p-2 bg-blue-50 border border-blue-200 rounded-lg">
                  <Merge className="w-4 h-4 text-blue-600" />
                  <span className="text-sm text-blue-700">
                    💡 Suggest merge into <strong>{mergeSuggestion.target_work_item_number}</strong>
                  </span>
                  {onMerge && (
                    <Button 
                      variant="outline" 
                      size="sm" 
                      className="h-6 text-xs ml-auto border-blue-300 text-blue-700"
                      onClick={() => onMerge(workItem, mergeSuggestion)}
                    >
                      Merge
                    </Button>
                  )}
                </div>
              )}
              
              {/* Notes preview */}
              {workItem.notes && (
                <div className="text-xs text-slate-500 bg-slate-50 p-2 rounded truncate">
                  📝 {workItem.notes}
                </div>
              )}
              
              {/* Action Buttons for Shop Mode */}
              {mode === 'shop' && workItem.status !== 'closed' && workItem.status !== 'cancelled' && (
                <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                  {workItem.status === 'pending_assignment' && onAssign && (
                    <Button 
                      size="sm" 
                      className="bg-blue-600 hover:bg-blue-700"
                      onClick={() => onAssign(workItem)}
                    >
                      <UserPlus className="w-4 h-4 mr-1" />
                      Assign Staff
                    </Button>
                  )}
                  {workItem.status === 'assigned' && onStatusChange && (
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => onStatusChange(workItem, 'confirmed')}
                    >
                      <CheckCircle2 className="w-4 h-4 mr-1" />
                      Confirm
                    </Button>
                  )}
                  {workItem.status === 'completed' && onStatusChange && (
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => onStatusChange(workItem, 'review_pending')}
                    >
                      <Star className="w-4 h-4 mr-1" />
                      Request Review
                    </Button>
                  )}
                  {workItem.status === 'review_pending' && onStatusChange && (
                    <Button 
                      size="sm" 
                      className="bg-emerald-600 hover:bg-emerald-700"
                      onClick={() => onStatusChange(workItem, 'closed')}
                    >
                      <CheckCircle2 className="w-4 h-4 mr-1" />
                      Close
                    </Button>
                  )}
                </div>
              )}
              
              {/* Action Buttons for Staff Mode */}
              {mode === 'staff' && (
                <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                  {workItem.status === 'assigned' && onStatusChange && (
                    <Button 
                      size="sm" 
                      className="bg-blue-600 hover:bg-blue-700"
                      onClick={() => onStatusChange(workItem, 'confirmed')}
                    >
                      <CheckCircle2 className="w-4 h-4 mr-1" />
                      Accept
                    </Button>
                  )}
                  {workItem.status === 'confirmed' && onStatusChange && (
                    <Button 
                      size="sm" 
                      className="bg-purple-600 hover:bg-purple-700"
                      onClick={() => onStatusChange(workItem, 'in_progress')}
                    >
                      <RefreshCcw className="w-4 h-4 mr-1" />
                      Start Work
                    </Button>
                  )}
                  {workItem.status === 'in_progress' && onStatusChange && (
                    <Button 
                      size="sm" 
                      className="bg-emerald-600 hover:bg-emerald-700"
                      onClick={() => onStatusChange(workItem, 'completed')}
                    >
                      <CheckCircle2 className="w-4 h-4 mr-1" />
                      Complete
                    </Button>
                  )}
                </div>
              )}
            </CardContent>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
};

export default WorkItemCard;
