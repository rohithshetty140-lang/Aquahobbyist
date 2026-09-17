import { useAuth, ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN } from '@/context/AuthContext';
import { useNavigate, useLocation } from 'react-router-dom';
import { User, Briefcase, Store, Shield, ChevronDown, Check } from 'lucide-react';
import { toast } from 'sonner';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
  DropdownMenuLabel
} from '@/components/ui/dropdown-menu';
import { Button } from '@/components/ui/button';

const roleIcons = {
  [ROLE_CUSTOMER]: User,
  [ROLE_EMPLOYEE]: Briefcase,
  [ROLE_SHOP_ADMIN]: Store,
  [ROLE_SUPER_ADMIN]: Shield
};

const roleLabels = {
  [ROLE_CUSTOMER]: 'Customer',
  [ROLE_EMPLOYEE]: 'Staff',
  [ROLE_SHOP_ADMIN]: 'Shop Admin',
  [ROLE_SUPER_ADMIN]: 'Super Admin'
};

const roleColors = {
  [ROLE_CUSTOMER]: 'text-sky-600',
  [ROLE_EMPLOYEE]: 'text-amber-600',
  [ROLE_SHOP_ADMIN]: 'text-emerald-600',
  [ROLE_SUPER_ADMIN]: 'text-purple-600'
};

export default function RoleSwitcher({ variant = 'light' }) {
  const { user, activeRole, dashboards, switchRole } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();

  // Don't show if user has only one role
  if (!['/', '/customer', '/staff', '/shop', '/super-admin'].includes(pathname) || !user || !dashboards || dashboards.length <= 1) {
    return null;
  }

  const handleRoleSwitch = async (role, path) => {
    if (role === activeRole) {
      navigate(path);
      return;
    }
    
    const result = await switchRole(role);
    if (result.success) {
      toast.success(`Switched to ${roleLabels[role]} view`);
      navigate(path);
    } else {
      toast.error(result.error || 'Failed to switch role');
    }
  };

  const ActiveIcon = roleIcons[activeRole] || User;
  const activeLabel = roleLabels[activeRole] || 'Customer';
  const activeColor = roleColors[activeRole] || 'text-sky-600';
  const isDark = variant === 'dark';

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button 
          variant="outline" 
          size="sm" 
          className={`gap-2 ${activeColor} ${isDark ? 'border-white/20 hover:bg-white/10' : 'border-current/30 hover:bg-current/5'}`}
          data-testid="role-switcher-button"
        >
          <ActiveIcon className="h-4 w-4" />
          <span className="hidden sm:inline">{activeLabel}</span>
          <ChevronDown className="h-3 w-3 opacity-50" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-48">
        <DropdownMenuLabel className="text-xs text-slate-500">
          Switch Role
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        {dashboards.map((dashboard) => {
          const Icon = roleIcons[dashboard.role] || User;
          const isActive = dashboard.role === activeRole;
          const color = roleColors[dashboard.role] || 'text-slate-600';
          
          return (
            <DropdownMenuItem
              key={dashboard.role}
              onClick={() => handleRoleSwitch(dashboard.role, dashboard.path)}
              className={`gap-3 cursor-pointer ${isActive ? 'bg-slate-100' : ''}`}
              data-testid={`role-option-${dashboard.role}`}
            >
              <Icon className={`h-4 w-4 ${color}`} />
              <span className="flex-1">{dashboard.label}</span>
              {isActive && <Check className="h-4 w-4 text-emerald-500" />}
            </DropdownMenuItem>
          );
        })}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
