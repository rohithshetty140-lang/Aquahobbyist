/**
 * BusinessPage - Shop Owner Business Hub
 * 
 * Central hub for all business management features.
 * Links to existing functionality where available.
 * 
 * Blueprint sections:
 * - Shop Information
 * - Services
 * - AMC Plans
 * - Staff & Attendance
 * - Business Operations
 * - Payments
 * - Social Links
 * - Customer Export
 * - AI Services
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import CommonHeader from '@/components/CommonHeader';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { 
  Store, 
  Wrench, 
  FileText, 
  Users, 
  Calendar, 
  CreditCard,
  Share2,
  Download,
  Bot,
  ChevronRight,
  Building2,
  Clock,
  Settings,
  Image
} from 'lucide-react';
import { motion } from 'framer-motion';

const BusinessPage = () => {
  const navigate = useNavigate();

  // Business sections configuration
  const businessSections = [
    {
      id: 'shop-info',
      title: 'Shop Information',
      description: 'Manage your shop details, address, and contact info',
      icon: Building2,
      color: 'bg-blue-500',
      route: null,
      status: 'coming_soon',
      statusLabel: 'Coming Soon'
    },
    {
      id: 'services',
      title: 'Services',
      description: 'Manage services, pricing, and extra charges',
      icon: Wrench,
      color: 'bg-emerald-500',
      route: '/admin/pricing',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'amc',
      title: 'AMC Plans',
      description: 'Manage annual maintenance contracts and visits',
      icon: FileText,
      color: 'bg-purple-500',
      route: '/admin/amc',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'staff',
      title: 'Staff Management',
      description: 'Add, edit staff members and manage roles',
      icon: Users,
      color: 'bg-orange-500',
      route: '/shop/staff',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'attendance',
      title: 'Staff Attendance',
      description: 'View attendance reports, working hours, and productivity',
      icon: Clock,
      color: 'bg-indigo-500',
      route: '/shop/attendance',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'operations',
      title: 'Business Operations',
      description: 'Working days, time slots, and booking rules',
      icon: Calendar,
      color: 'bg-cyan-500',
      route: '/admin/slots',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'payments',
      title: 'UPI / Payment Settings',
      description: 'Configure UPI payment details for your shop',
      icon: CreditCard,
      color: 'bg-green-500',
      route: '/admin/settings',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'gallery',
      title: 'Gallery',
      description: 'Upload images for customer home auto-sliding gallery',
      icon: Image,
      color: 'bg-rose-500',
      route: '/admin/gallery',
      status: 'available',
      statusLabel: null
    },
    {
      id: 'social',
      title: 'Social Links',
      description: 'WhatsApp, Instagram, and social media links',
      icon: Share2,
      color: 'bg-pink-500',
      route: null,
      status: 'coming_soon',
      statusLabel: 'Coming Soon'
    },
    {
      id: 'export',
      title: 'Customer Export',
      description: 'Export booking and order data',
      icon: Download,
      color: 'bg-slate-500',
      route: null,
      status: 'coming_soon',
      statusLabel: 'Coming Soon'
    },
    {
      id: 'ai',
      title: 'AI Services',
      description: 'AI assistant settings and usage tracking',
      icon: Bot,
      color: 'bg-violet-500',
      route: null,
      status: 'coming_soon',
      statusLabel: 'Coming Soon'
    }
  ];

  const handleSectionClick = (section) => {
    if (section.route) {
      navigate(section.route);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900" data-testid="business-page">
      <CommonHeader title="Business" showBack backPath="/shop" />
      
      <div className="p-4 pb-24">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Settings className="w-6 h-6 text-emerald-400" />
            Business Management
          </h1>
          <p className="text-slate-400 mt-1">
            Configure your shop settings and operations
          </p>
        </div>

        {/* Business Sections Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {businessSections.map((section, index) => {
            const Icon = section.icon;
            const isAvailable = section.status === 'available' || section.status === 'view_only';
            
            return (
              <motion.div
                key={section.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
              >
                <Card 
                  className={`
                    bg-slate-800/50 border-slate-700 
                    ${isAvailable ? 'hover:bg-slate-800 hover:border-slate-600 cursor-pointer' : 'opacity-60'}
                    transition-all duration-200
                  `}
                  onClick={() => isAvailable && handleSectionClick(section)}
                  data-testid={`business-section-${section.id}`}
                >
                  <CardContent className="p-4">
                    <div className="flex items-start gap-4">
                      {/* Icon */}
                      <div className={`
                        w-12 h-12 rounded-xl ${section.color} 
                        flex items-center justify-center flex-shrink-0
                        ${!isAvailable && 'opacity-50'}
                      `}>
                        <Icon className="w-6 h-6 text-white" />
                      </div>
                      
                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <h3 className="text-white font-semibold truncate">
                            {section.title}
                          </h3>
                          {section.statusLabel && (
                            <Badge 
                              variant="outline" 
                              className={`
                                text-xs flex-shrink-0
                                ${section.status === 'coming_soon' 
                                  ? 'border-amber-500/50 text-amber-400' 
                                  : 'border-blue-500/50 text-blue-400'}
                              `}
                            >
                              {section.statusLabel}
                            </Badge>
                          )}
                        </div>
                        <p className="text-slate-400 text-sm line-clamp-2">
                          {section.description}
                        </p>
                      </div>
                      
                      {/* Arrow */}
                      {isAvailable && (
                        <ChevronRight className="w-5 h-5 text-slate-500 flex-shrink-0" />
                      )}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>

        {/* Quick Stats (Optional) */}
        <div className="mt-8">
          <h2 className="text-lg font-semibold text-white mb-4">Quick Overview</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <QuickStatCard 
              icon={Wrench} 
              label="Active Services" 
              onClick={() => navigate('/admin/pricing')}
              testId="quick-stat-services"
            />
            <QuickStatCard 
              icon={FileText} 
              label="AMC Plans" 
              onClick={() => navigate('/admin/amc')}
              testId="quick-stat-amc"
            />
            <QuickStatCard 
              icon={Users} 
              label="Staff Members" 
              onClick={() => navigate('/shop/staff')}
              testId="quick-stat-staff"
            />
            <QuickStatCard 
              icon={Calendar} 
              label="Working Days" 
              onClick={() => navigate('/admin/slots')}
              testId="quick-stat-slots"
            />
          </div>
        </div>
      </div>
    </div>
  );
};

// Quick stat card component
const QuickStatCard = ({ icon: Icon, label, onClick, testId }) => (
  <Card 
    className="bg-slate-800/30 border-slate-700 hover:bg-slate-800/50 cursor-pointer transition-all"
    onClick={onClick}
    data-testid={testId}
  >
    <CardContent className="p-4 flex flex-col items-center justify-center text-center">
      <Icon className="w-6 h-6 text-slate-400 mb-2" />
      <span className="text-sm text-slate-300">{label}</span>
    </CardContent>
  </Card>
);

export default BusinessPage;
