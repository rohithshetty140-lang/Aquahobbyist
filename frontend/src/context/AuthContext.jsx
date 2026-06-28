import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const AuthContext = createContext(null);

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Role constants (must match backend)
export const ROLE_CUSTOMER = "customer";
export const ROLE_EMPLOYEE = "employee";
export const ROLE_SHOP_ADMIN = "shop_admin";
export const ROLE_SUPER_ADMIN = "super_admin";

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);
  const [activeRole, setActiveRole] = useState(null);
  const [dashboards, setDashboards] = useState([]);

  const fetchRoles = useCallback(async (authToken) => {
    try {
      const response = await axios.get(`${API}/auth/roles`, {
        headers: { Authorization: `Bearer ${authToken}` }
      });
      setActiveRole(response.data.active_role);
      setDashboards(response.data.dashboards || []);
      return response.data;
    } catch (error) {
      console.error('Failed to fetch roles:', error);
      return null;
    }
  }, []);

  useEffect(() => {
    const initAuth = async () => {
      if (token) {
        try {
          const response = await axios.get(`${API}/auth/me`, {
            headers: { Authorization: `Bearer ${token}` }
          });
          setUser(response.data);
          await fetchRoles(token);
        } catch (error) {
          console.error('Auth init error:', error);
          localStorage.removeItem('token');
          setToken(null);
          setUser(null);
          setActiveRole(null);
          setDashboards([]);
        }
      }
      setLoading(false);
    };
    initAuth();
  }, [token, fetchRoles]);

  const login = async (name, phone, city = 'Thane') => {
    try {
      const response = await axios.post(`${API}/auth/login`, {
        name,
        phone,
        city
      });
      const { token: newToken, user: userData } = response.data;
      localStorage.setItem('token', newToken);
      setToken(newToken);
      setUser(userData);
      await fetchRoles(newToken);
      return { success: true, user: userData };
    } catch (error) {
      console.error('Login error:', error);
      return { success: false, error: error.response?.data?.detail || 'Login failed' };
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setActiveRole(null);
    setDashboards([]);
  };

  const switchRole = async (role) => {
    if (!token) return { success: false, error: 'Not authenticated' };
    
    try {
      const response = await axios.post(
        `${API}/auth/switch-role`,
        { role },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      const { token: newToken, user: userData, active_role } = response.data;
      localStorage.setItem('token', newToken);
      setToken(newToken);
      setUser(userData);
      setActiveRole(active_role);
      return { success: true, activeRole: active_role };
    } catch (error) {
      console.error('Switch role error:', error);
      return { success: false, error: error.response?.data?.detail || 'Failed to switch role' };
    }
  };

  const getAuthHeaders = () => ({
    Authorization: `Bearer ${token}`
  });

  // Helper methods for role checking
  const hasRole = (role) => {
    return user?.roles?.includes(role) || false;
  };

  const isAdmin = () => {
    return hasRole(ROLE_SHOP_ADMIN) || hasRole(ROLE_SUPER_ADMIN) || user?.is_admin;
  };

  const isStaff = () => {
    return hasRole(ROLE_EMPLOYEE) || isAdmin();
  };

  const isSuperAdmin = () => {
    return hasRole(ROLE_SUPER_ADMIN);
  };

  return (
    <AuthContext.Provider value={{ 
      user, 
      token, 
      loading, 
      login, 
      logout, 
      getAuthHeaders,
      // Role-related
      activeRole,
      dashboards,
      switchRole,
      hasRole,
      isAdmin,
      isStaff,
      isSuperAdmin,
      // Constants
      ROLE_CUSTOMER,
      ROLE_EMPLOYEE,
      ROLE_SHOP_ADMIN,
      ROLE_SUPER_ADMIN
    }}>
      {children}
    </AuthContext.Provider>
  );
};
