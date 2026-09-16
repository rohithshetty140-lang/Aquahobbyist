import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { useAuth } from './AuthContext';

const API = process.env.REACT_APP_BACKEND_URL;

const ShopContext = createContext(null);

export const useShop = () => {
  const context = useContext(ShopContext);
  if (!context) {
    throw new Error('useShop must be used within a ShopProvider');
  }
  return context;
};

export const ShopProvider = ({ children }) => {
  const { user, token, getAuthHeaders } = useAuth();
  const [currentShop, setCurrentShop] = useState(null);
  const [connectedShops, setConnectedShops] = useState([]);
  const [loading, setLoading] = useState(true);
  const [hasConnections, setHasConnections] = useState(false);

  const fetchShops = useCallback(async () => {
    if (!token) {
      setLoading(false);
      return;
    }

    try {
      const response = await axios.get(`${API}/api/customer/shops`, {
        headers: getAuthHeaders()
      });
      
      setConnectedShops(response.data.connected_shops || []);
      setCurrentShop(response.data.current_shop);
      setHasConnections(response.data.has_connections);
    } catch (error) {
      console.error('Error fetching shops:', error);
      // On error, try to get current shop as fallback
      try {
        const fallback = await axios.get(`${API}/api/customer/current-shop`, {
          headers: getAuthHeaders()
        });
        if (fallback.data.shop) {
          setCurrentShop(fallback.data.shop);
          setConnectedShops([fallback.data.shop]);
        }
      } catch (e) {
        console.error('Fallback also failed:', e);
      }
    } finally {
      setLoading(false);
    }
  }, [token, getAuthHeaders]);

  useEffect(() => {
    if (user && token) {
      fetchShops();
    } else {
      setCurrentShop(null);
      setConnectedShops([]);
      setLoading(false);
    }
  }, [user, token, fetchShops]);

  const switchShop = async (shopId) => {
    try {
      const response = await axios.post(
        `${API}/api/customer/shops/switch`,
        { shop_id: shopId },
        { headers: getAuthHeaders() }
      );
      setCurrentShop(response.data.current_shop);
      // Refresh shops list
      await fetchShops();
      return response.data;
    } catch (error) {
      console.error('Error switching shop:', error);
      throw error;
    }
  };

  const connectToShop = async (shopId) => {
    try {
      const response = await axios.post(
        `${API}/api/customer/shops/connect`,
        { shop_id: shopId },
        { headers: getAuthHeaders() }
      );
      await fetchShops();
      return response.data;
    } catch (error) {
      console.error('Error connecting to shop:', error);
      throw error;
    }
  };

  const disconnectFromShop = async (shopId) => {
    try {
      const response = await axios.post(
        `${API}/api/customer/shops/disconnect`,
        { shop_id: shopId },
        { headers: getAuthHeaders() }
      );
      await fetchShops();
      return response.data;
    } catch (error) {
      console.error('Error disconnecting from shop:', error);
      throw error;
    }
  };

  const refreshShops = () => {
    return fetchShops();
  };

  const value = {
    currentShop,
    connectedShops,
    hasConnections,
    loading,
    switchShop,
    connectToShop,
    disconnectFromShop,
    refreshShops,
    // Helper getters
    currentShopId: currentShop?.id || null,
    currentShopName: currentShop?.name || 'Select Shop'
  };

  return (
    <ShopContext.Provider value={value}>
      {children}
    </ShopContext.Provider>
  );
};

export default ShopContext;
