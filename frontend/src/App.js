import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider, useAuth, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN, ROLE_EMPLOYEE, ROLE_CUSTOMER } from "@/context/AuthContext";
import { ShopProvider, useShop } from "@/context/ShopContext";
import { ShopScope } from "@/components/ShopScope";
import LoginPage from "@/pages/LoginPage";
import HomePage from "@/pages/HomePage";
import CustomerHome from "@/pages/CustomerHome";
import CustomerProfilePage from "@/pages/CustomerProfilePage";
import OrdersPage from "@/pages/OrdersPage";
import OrderHistoryPage from "@/pages/OrderHistoryPage";
import BookServicePage from "@/pages/BookServicePage";
import AskAIPage from "@/pages/AskAIPage";
import AddressPage from "@/pages/AddressPage";
import ShopPage from "@/pages/ShopPage";
import AdminDashboard from "@/pages/AdminDashboard";
import AdminPricingPage from "@/pages/AdminPricingPage";
import AdminSlotPage from "@/pages/AdminSlotPage";
import AdminSettingsPage from "@/pages/AdminSettingsPage";
import AdminProductsPage from "@/pages/AdminProductsPage";
import AdminAmcPage from "@/pages/AdminAmcPage";
import GalleryPage from "@/pages/GalleryPage";
import AdminGalleryPage from "@/pages/AdminGalleryPage";
import AdminUsersPage from "@/pages/AdminUsersPage";
import ProfilePage from "@/pages/ProfilePage";
import StaffRequestsPage from "@/pages/StaffRequestsPage";
import ShopRequestsPage from "@/pages/ShopRequestsPage";
import BusinessConfigPage from "@/pages/BusinessConfigPage";
import StaffDashboard from "@/pages/StaffDashboard";
import ShopDashboard from "@/pages/ShopDashboard";
import SuperAdminDashboard from "@/pages/SuperAdminDashboard";
import ActivityHistoryPage from "@/pages/ActivityHistoryPage";
import StaffManagementPage from "@/pages/StaffManagementPage";
import StaffDashboardPage from "@/pages/StaffDashboardPage";
import StaffTaskApp from "@/pages/StaffTaskApp";
import BusinessPage from "@/pages/BusinessPage";
import OwnerAttendancePage from "@/pages/OwnerAttendancePage";
import PlatformShopsPage from "@/pages/PlatformShopsPage";
import AmcImportPage from "@/pages/AmcImportPage";
import ShopInformationPage from "@/pages/ShopInformationPage";
import CustomerExportPage from "@/pages/CustomerExportPage";
import ProductCategoriesPage from "@/pages/ProductCategoriesPage";
import OwnerMorePage from "@/pages/OwnerMorePage";
import { OwnerFrame } from '@/components/owner/OwnerFrame';
import "@/App.css";

const ProtectedRoute = ({ children, requiredRoles = [], staffOnly = false, adminOnly = false }) => {
  const { user, loading, hasRole, isAdmin, isStaff } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }
  
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  
  // Check admin access (backward compatible)
  if (adminOnly && !isAdmin()) {
    return <Navigate to="/" replace />;
  }
  
  // Check staff access
  if (staffOnly && !isStaff()) {
    return <Navigate to="/" replace />;
  }
  
  // Check specific roles
  if (requiredRoles.length > 0) {
    const hasRequiredRole = requiredRoles.some(role => hasRole(role));
    if (!hasRequiredRole) {
      return <Navigate to="/" replace />;
    }
  }
  
  return children;
};

// Role-Based Landing - Redirects to appropriate dashboard based on active role
const RoleBasedLanding = () => {
  const { activeRole, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }
  
  // Redirect based on active role
  switch (activeRole) {
    case ROLE_SUPER_ADMIN:
      return <Navigate to="/super-admin" replace />;
    case ROLE_SHOP_ADMIN:
      return <Navigate to="/shop" replace />;
    case ROLE_EMPLOYEE:
      return <Navigate to="/staff" replace />;
    case ROLE_CUSTOMER:
    default:
      return <CustomerHome />;
  }
};

function AppRoutes() {
  const { user, loading } = useAuth();
  const { currentShopId, mode } = useShop();
  
  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }

  return (
    <Routes key={`${mode}-${currentShopId || 'none'}`}>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      
      {/* Role-Based Landing */}
      <Route path="/" element={
        <ProtectedRoute>
          <RoleBasedLanding />
        </ProtectedRoute>
      } />
      
      {/* Customer Routes */}
      <Route path="/staff/tasks" element={<ProtectedRoute requiredRoles={[ROLE_EMPLOYEE]}><StaffTaskApp /></ProtectedRoute>} />
      <Route path="/staff/profile" element={<ProtectedRoute requiredRoles={[ROLE_EMPLOYEE]}><StaffTaskApp /></ProtectedRoute>} />
      <Route path="/customer" element={
        <ProtectedRoute>
          <CustomerHome />
        </ProtectedRoute>
      } />
      <Route path="/book" element={
        <ProtectedRoute>
          <BookServicePage />
        </ProtectedRoute>
      } />
      <Route path="/ask-ai" element={
        <ProtectedRoute>
          <AskAIPage />
        </ProtectedRoute>
      } />
      <Route path="/address" element={
        <ProtectedRoute>
          <AddressPage />
        </ProtectedRoute>
      } />
      <Route path="/store" element={
        <ProtectedRoute>
          <ShopPage />
        </ProtectedRoute>
      } />
      <Route path="/store/orders" element={
        <ProtectedRoute>
          <OrderHistoryPage />
        </ProtectedRoute>
      } />
      <Route path="/gallery" element={
        <ProtectedRoute>
          <GalleryPage />
        </ProtectedRoute>
      } />
      <Route path="/orders" element={
        <ProtectedRoute>
          <OrderHistoryPage />
        </ProtectedRoute>
      } />
      <Route path="/activity-history" element={
        <ProtectedRoute>
          <ActivityHistoryPage />
        </ProtectedRoute>
      } />
      <Route path="/profile" element={
        <ProtectedRoute>
          <CustomerProfilePage />
        </ProtectedRoute>
      } />
      <Route path="/profile-roles" element={
        <ProtectedRoute>
          <ProfilePage />
        </ProtectedRoute>
      } />
      
      {/* Staff Dashboard Routes */}
      <Route path="/staff" element={
        <ProtectedRoute requiredRoles={[ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <StaffTaskApp />
        </ProtectedRoute>
      } />
      
      {/* Staff My Tasks Dashboard - New Staff View */}
      <Route path="/staff/my-tasks" element={
        <ProtectedRoute requiredRoles={[ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <StaffTaskApp />
        </ProtectedRoute>
      } />
      
      {/* Shop Admin Dashboard Routes */}
      <Route path="/shop" element={
        <ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <ShopDashboard />
        </ProtectedRoute>
      } />
      
      {/* Staff Management - Owner Only */}
      <Route path="/shop/staff" element={
        <ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <StaffManagementPage />
        </ProtectedRoute>
      } />
      
      {/* Business Hub - Shop Owner Business Management */}
      <Route path="/shop/more" element={<ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}><OwnerMorePage /></ProtectedRoute>} />
      <Route path="/shop/settings" element={<ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}><AdminSettingsPage /></ProtectedRoute>} />
      <Route path="/shop/amc-import" element={<ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}><AmcImportPage /></ProtectedRoute>} />
      <Route path="/shop/business" element={
        <ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <BusinessPage />
        </ProtectedRoute>
      } />
      
      {/* Owner Attendance View */}
      <Route path="/shop/attendance" element={
        <ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <OwnerAttendancePage />
        </ProtectedRoute>
      } />
      
      {/* Super Admin Dashboard */}
      <Route path="/shop/information" element={<ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN]}><ShopInformationPage /></ProtectedRoute>} />
      <Route path="/shop/customers" element={<ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN]}><CustomerExportPage /></ProtectedRoute>} />
      <Route path="/shop/categories" element={<ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN]}><ProductCategoriesPage /></ProtectedRoute>} />
      <Route path="/admin/shops" element={<ProtectedRoute requiredRoles={[ROLE_SUPER_ADMIN]}><PlatformShopsPage /></ProtectedRoute>} />
      <Route path="/admin/analytics" element={<ProtectedRoute requiredRoles={[ROLE_SUPER_ADMIN]}><SuperAdminDashboard /></ProtectedRoute>} />
      <Route path="/super-admin/settings" element={<ProtectedRoute requiredRoles={[ROLE_SUPER_ADMIN]}><AdminSettingsPage /></ProtectedRoute>} />
      <Route path="/super-admin" element={
        <ProtectedRoute requiredRoles={[ROLE_SUPER_ADMIN]}>
          <SuperAdminDashboard />
        </ProtectedRoute>
      } />
      
      {/* Legacy Admin Dashboard - REDIRECT to /shop */}
      {/* AdminDashboard.jsx is decommissioned - Shop Owners use ShopDashboard */}
      <Route path="/admin" element={
        <ProtectedRoute adminOnly>
          <Navigate to="/shop" replace />
        </ProtectedRoute>
      } />
      <Route path="/admin/pricing" element={
        <ProtectedRoute adminOnly>
          <AdminPricingPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/slots" element={
        <ProtectedRoute adminOnly>
          <AdminSlotPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/settings" element={
        <ProtectedRoute adminOnly>
          <AdminSettingsPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/products" element={
        <ProtectedRoute adminOnly>
          <AdminProductsPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/amc" element={
        <ProtectedRoute adminOnly>
          <AdminAmcPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/gallery" element={
        <ProtectedRoute adminOnly>
          <AdminGalleryPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/users" element={
        <ProtectedRoute adminOnly>
          <AdminUsersPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/staff-requests" element={
        <ProtectedRoute adminOnly>
          <StaffRequestsPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/shop-requests" element={
        <ProtectedRoute requiredRoles={[ROLE_SUPER_ADMIN]}>
          <ShopRequestsPage />
        </ProtectedRoute>
      } />
      <Route path="/admin/business-config" element={
        <ProtectedRoute requiredRoles={[ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]}>
          <BusinessConfigPage />
        </ProtectedRoute>
      } />
      
      {/* Catch-all redirect */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ShopProvider>
          <ShopScope><OwnerFrame><AppRoutes /></OwnerFrame></ShopScope>
          <Toaster position="top-center" richColors />
        </ShopProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
