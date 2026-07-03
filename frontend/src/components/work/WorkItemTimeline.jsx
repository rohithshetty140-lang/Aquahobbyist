/**
 * WorkItemTimeline - Display complete activity timeline for a work item
 */
import { useState, useEffect } from 'react';
import { 
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import {
  FileText,
  UserPlus,
  UserMinus,
  RefreshCcw,
  Merge,
  Split,
  Archive,
  RotateCcw,
  CheckCircle2,
  AlertCircle,
  Clock,
  User,
  Loader2,
  Edit,
  Calendar,
  Star
} from 'lucide-react';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ACTION_CONFIG = {
  created: { icon: FileText, color: 'text-slate-600', bg: 'bg-slate-100', label: 'Created' },
  assignment: { icon: UserPlus, color: 'text-blue-600', bg: 'bg-blue-100', label: 'Staff Assigned' },
  reassignment: { icon: RefreshCcw, color: 'text-purple-600', bg: 'bg-purple-100', label: 'Staff Reassigned' },
  unassignment: { icon: UserMinus, color: 'text-red-600', bg: 'bg-red-100', label: 'Staff Removed' },
  status_change: { icon: RefreshCcw, color: 'text-amber-600', bg: 'bg-amber-100', label: 'Status Changed' },
  merge: { icon: Merge, color: 'text-indigo-600', bg: 'bg-indigo-100', label: 'Merged' },
  split: { icon: Split, color: 'text-cyan-600', bg: 'bg-cyan-100', label: 'Split' },
  archive: { icon: Archive, color: 'text-slate-600', bg: 'bg-slate-200', label: 'Archived' },
  restore: { icon: RotateCcw, color: 'text-emerald-600', bg: 'bg-emerald-100', label: 'Restored' },
  completion: { icon: CheckCircle2, color: 'text-emerald-600', bg: 'bg-emerald-100', label: 'Completed' },
  notes_updated: { icon: Edit, color: 'text-slate-600', bg: 'bg-slate-100', label: 'Notes Updated' },
  schedule_change: { icon: Calendar, color: 'text-blue-600', bg: 'bg-blue-100', label: 'Schedule Changed' },
  priority_change: { icon: AlertCircle, color: 'text-orange-600', bg: 'bg-orange-100', label: 'Priority Changed' },
  task_added: { icon: FileText, color: 'text-emerald-600', bg: 'bg-emerald-100', label: 'Task Added' },
  task_removed: { icon: FileText, color: 'text-red-600', bg: 'bg-red-100', label: 'Task Removed' },
};

const formatDate = (isoString) => {
  if (!isoString) return '';
  const date = new Date(isoString);
  return date.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

const formatValue = (value) => {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
};

export const WorkItemTimeline = ({
  isOpen,
  onClose,
  workItem,
  getAuthHeaders,
}) => {
  const [loading, setLoading] = useState(false);
  const [timeline, setTimeline] = useState([]);
  const [assignmentHistory, setAssignmentHistory] = useState([]);
  
  useEffect(() => {
    if (isOpen && workItem) {
      fetchTimeline();
    }
  }, [isOpen, workItem]);
  
  const fetchTimeline = async () => {
    setLoading(true);
    try {
      const response = await axios.get(
        `${API}/work-items/${workItem.id}/timeline`,
        { headers: getAuthHeaders() }
      );
      setTimeline(response.data.activity_log || []);
      setAssignmentHistory(response.data.staff_assignment_history || []);
    } catch (error) {
      console.error('Error fetching timeline:', error);
    }
    setLoading(false);
  };
  
  // Combine and sort timeline entries
  const combinedTimeline = [
    ...timeline.map(entry => ({ ...entry, type: 'activity' })),
  ].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[90vh]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Clock className="w-5 h-5 text-blue-600" />
            Timeline: {workItem?.work_item_number}
          </DialogTitle>
          <DialogDescription>
            Complete activity history for this work item
          </DialogDescription>
        </DialogHeader>
        
        <ScrollArea className="max-h-[60vh] pr-4">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
              <span className="ml-2 text-slate-600">Loading timeline...</span>
            </div>
          ) : combinedTimeline.length === 0 ? (
            <div className="text-center py-8 text-slate-500">
              No activity recorded yet
            </div>
          ) : (
            <div className="space-y-4">
              {combinedTimeline.map((entry, index) => {
                const config = ACTION_CONFIG[entry.action] || ACTION_CONFIG.created;
                const Icon = config.icon;
                
                return (
                  <div key={index} className="relative pl-8">
                    {/* Timeline line */}
                    {index < combinedTimeline.length - 1 && (
                      <div className="absolute left-3 top-8 bottom-0 w-0.5 bg-slate-200" />
                    )}
                    
                    {/* Icon */}
                    <div className={`absolute left-0 top-0 w-6 h-6 rounded-full ${config.bg} flex items-center justify-center`}>
                      <Icon className={`w-3.5 h-3.5 ${config.color}`} />
                    </div>
                    
                    {/* Content */}
                    <div className="bg-white border border-slate-200 rounded-lg p-3 shadow-sm">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <Badge className={`${config.bg} ${config.color} border-0`}>
                            {config.label}
                          </Badge>
                          <p className="mt-1 text-sm text-slate-700">
                            {entry.details || config.label}
                          </p>
                        </div>
                      </div>
                      
                      {/* Value changes */}
                      {(entry.old_value !== undefined || entry.new_value !== undefined) && (
                        <div className="mt-2 text-xs bg-slate-50 rounded p-2 space-y-1">
                          {entry.old_value !== undefined && entry.old_value !== null && (
                            <div className="flex items-center gap-2">
                              <span className="text-slate-500">From:</span>
                              <code className="bg-red-50 text-red-600 px-1 rounded">
                                {formatValue(entry.old_value)}
                              </code>
                            </div>
                          )}
                          {entry.new_value !== undefined && entry.new_value !== null && (
                            <div className="flex items-center gap-2">
                              <span className="text-slate-500">To:</span>
                              <code className="bg-emerald-50 text-emerald-600 px-1 rounded">
                                {formatValue(entry.new_value)}
                              </code>
                            </div>
                          )}
                        </div>
                      )}
                      
                      {/* User & Timestamp */}
                      <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
                        <div className="flex items-center gap-1">
                          <User className="w-3 h-3" />
                          <span>{entry.user_name || 'System'}</span>
                          {entry.user_role && (
                            <Badge variant="outline" className="text-[10px] h-4 px-1">
                              {entry.user_role}
                            </Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {formatDate(entry.timestamp)}
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </ScrollArea>
        
        {/* Staff Assignment History Section */}
        {assignmentHistory.length > 0 && (
          <>
            <Separator className="my-4" />
            <div>
              <h4 className="font-medium text-sm text-slate-700 mb-2 flex items-center gap-2">
                <UserPlus className="w-4 h-4" />
                Staff Assignment History
              </h4>
              <div className="space-y-2 max-h-[150px] overflow-y-auto">
                {assignmentHistory.map((entry, index) => (
                  <div 
                    key={index}
                    className="flex items-center justify-between text-sm bg-slate-50 p-2 rounded"
                  >
                    <div className="flex items-center gap-2">
                      <Badge className={
                        entry.action === 'assigned' ? 'bg-emerald-100 text-emerald-700' :
                        entry.action === 'removed' ? 'bg-red-100 text-red-700' :
                        'bg-amber-100 text-amber-700'
                      }>
                        {entry.action}
                      </Badge>
                      <span className="font-medium">{entry.staff_name}</span>
                      <span className="text-slate-500">as {entry.role}</span>
                    </div>
                    <span className="text-xs text-slate-500">
                      {formatDate(entry.timestamp)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
};

export default WorkItemTimeline;
