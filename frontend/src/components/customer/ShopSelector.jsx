import React, { useState } from 'react';
import { Store, ChevronDown, Check, Plus, Search, X } from 'lucide-react';
import { useShop } from '@/context/ShopContext';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { toast } from 'sonner';
import axios from 'axios';
import { useAuth } from '@/context/AuthContext';

const API = process.env.REACT_APP_BACKEND_URL;

const ShopSelector = ({ variant = 'dropdown', showLabel = true, className = '' }) => {
  const { currentShop, connectedShops, switchShop, connectToShop, loading } = useShop();
  const { getAuthHeaders } = useAuth();
  const [showBrowseDialog, setShowBrowseDialog] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  const handleSwitchShop = async (shop) => {
    try {
      await switchShop(shop.id);
      toast.success(`Switched to ${shop.name}`);
    } catch (error) {
      toast.error('Failed to switch shop');
    }
  };

  const handleSearchShops = async (query) => {
    setSearchQuery(query);
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }

    setSearching(true);
    try {
      const response = await axios.get(`${API}/api/shops/search?q=${encodeURIComponent(query)}`, {
        headers: getAuthHeaders()
      });
      setSearchResults(response.data || []);
    } catch (error) {
      console.error('Search error:', error);
    } finally {
      setSearching(false);
    }
  };

  const handleConnectToShop = async (shop) => {
    try {
      await connectToShop(shop.id);
      toast.success(`Connected to ${shop.name}`);
      setShowBrowseDialog(false);
      setSearchQuery('');
      setSearchResults([]);
    } catch (error) {
      toast.error('Failed to connect to shop');
    }
  };

  if (loading) {
    return (
      <div className={`flex items-center gap-2 text-slate-400 ${className}`}>
        <Store className="w-4 h-4" />
        <span className="text-sm">Loading...</span>
      </div>
    );
  }

  // Friendly empty state for a brand-new customer with no shop yet
  if (variant === 'prompt') {
    return (
      <>
        <section className="px-6 py-6" data-testid="connect-shop-prompt">
          <div className="rounded-2xl border border-sky-100 bg-white p-6 text-center space-y-3">
            <div className="w-12 h-12 mx-auto rounded-xl bg-sky-50 flex items-center justify-center">
              <Store className="w-6 h-6 text-sky-600" />
            </div>
            <h3 className="font-heading text-lg font-bold text-slate-800">Welcome!</h3>
            <p className="text-sm text-slate-500">Please connect to a shop to browse products and services.</p>
            <Button className="w-full h-12" data-testid="open-connect-shop" onClick={() => setShowBrowseDialog(true)}>
              <Search className="w-4 h-4 mr-2" />Connect Shop
            </Button>
          </div>
        </section>
        <BrowseShopsDialog
          open={showBrowseDialog}
          onOpenChange={setShowBrowseDialog}
          searchQuery={searchQuery}
          onSearch={handleSearchShops}
          searchResults={searchResults}
          searching={searching}
          connectedShops={connectedShops}
          onConnect={handleConnectToShop}
        />
      </>
    );
  }

  // Compact variant for headers
  if (variant === 'compact') {
    return (
      <>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button 
              className={`flex items-center gap-1.5 px-2 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors ${className}`}
              data-testid="shop-selector-compact"
            >
              <Store className="w-3.5 h-3.5 text-slate-600" />
              <span className="text-xs font-medium text-slate-700 max-w-[100px] truncate">
                {currentShop?.name || 'Select Shop'}
              </span>
              <ChevronDown className="w-3 h-3 text-slate-400" />
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-56">
            {connectedShops.length > 0 ? (
              <>
                <div className="px-2 py-1.5 text-xs font-medium text-slate-500">Your Shops</div>
                {connectedShops.map((shop) => (
                  <DropdownMenuItem
                    key={shop.id}
                    onClick={() => handleSwitchShop(shop)}
                    className="flex items-center justify-between"
                    data-testid={`shop-option-${shop.id}`}
                  >
                    <span className="truncate">{shop.name}</span>
                    {currentShop?.id === shop.id && (
                      <Check className="w-4 h-4 text-green-500" />
                    )}
                  </DropdownMenuItem>
                ))}
                <DropdownMenuSeparator />
              </>
            ) : null}
            <DropdownMenuItem onClick={() => setShowBrowseDialog(true)}>
              <Plus className="w-4 h-4 mr-2" />
              Browse Shops
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <BrowseShopsDialog
          open={showBrowseDialog}
          onOpenChange={setShowBrowseDialog}
          searchQuery={searchQuery}
          onSearch={handleSearchShops}
          searchResults={searchResults}
          searching={searching}
          connectedShops={connectedShops}
          onConnect={handleConnectToShop}
        />
      </>
    );
  }

  // Default dropdown variant
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button 
            className={`flex items-center gap-2 px-3 py-2 rounded-xl bg-white border border-slate-200 hover:border-slate-300 transition-colors ${className}`}
            data-testid="shop-selector"
          >
            <Store className="w-4 h-4 text-sky-600" />
            <div className="flex flex-col items-start">
              {showLabel && <span className="text-[10px] text-slate-400">Current Shop</span>}
              <span className="text-sm font-medium text-slate-700 max-w-[150px] truncate">
                {currentShop?.name || 'Select a Shop'}
              </span>
            </div>
            <ChevronDown className="w-4 h-4 text-slate-400 ml-auto" />
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="w-64">
          {connectedShops.length > 0 ? (
            <>
              <div className="px-2 py-1.5 text-xs font-medium text-slate-500">Connected Shops</div>
              {connectedShops.map((shop) => (
                <DropdownMenuItem
                  key={shop.id}
                  onClick={() => handleSwitchShop(shop)}
                  className="flex items-center justify-between py-2"
                  data-testid={`shop-option-${shop.id}`}
                >
                  <div>
                    <div className="font-medium">{shop.name}</div>
                    {shop.city && (
                      <div className="text-xs text-slate-500">{shop.city}</div>
                    )}
                  </div>
                  {currentShop?.id === shop.id && (
                    <Check className="w-4 h-4 text-green-500" />
                  )}
                </DropdownMenuItem>
              ))}
              <DropdownMenuSeparator />
            </>
          ) : (
            <div className="px-2 py-3 text-sm text-slate-500 text-center">
              No shops connected yet
            </div>
          )}
          <DropdownMenuItem onClick={() => setShowBrowseDialog(true)} className="text-sky-600">
            <Plus className="w-4 h-4 mr-2" />
            Browse & Connect to Shops
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <BrowseShopsDialog
        open={showBrowseDialog}
        onOpenChange={setShowBrowseDialog}
        searchQuery={searchQuery}
        onSearch={handleSearchShops}
        searchResults={searchResults}
        searching={searching}
        connectedShops={connectedShops}
        onConnect={handleConnectToShop}
      />
    </>
  );
};

// Browse shops dialog component
const BrowseShopsDialog = ({ 
  open, 
  onOpenChange, 
  searchQuery, 
  onSearch, 
  searchResults, 
  searching,
  connectedShops,
  onConnect 
}) => {
  const connectedIds = new Set(connectedShops.map(s => s.id));

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Browse Shops</DialogTitle>
        </DialogHeader>
        
        <div className="space-y-4">
          {/* Search Input */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input
              placeholder="Search shops by name..."
              value={searchQuery}
              onChange={(e) => onSearch(e.target.value)}
              className="pl-9"
              data-testid="shop-search-input"
            />
            {searchQuery && (
              <button 
                onClick={() => onSearch('')}
                className="absolute right-3 top-1/2 -translate-y-1/2"
              >
                <X className="w-4 h-4 text-slate-400 hover:text-slate-600" />
              </button>
            )}
          </div>

          {/* Results */}
          <div className="max-h-[300px] overflow-y-auto space-y-2">
            {searching ? (
              <div className="text-center py-8 text-slate-500">
                Searching...
              </div>
            ) : searchResults.length > 0 ? (
              searchResults.map((shop) => (
                <div 
                  key={shop.id}
                  className="flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:border-slate-300"
                >
                  <div>
                    <div className="font-medium">{shop.name}</div>
                    {shop.city && (
                      <div className="text-xs text-slate-500">{shop.city}</div>
                    )}
                    {shop.address && (
                      <div className="text-xs text-slate-400 truncate max-w-[200px]">{shop.address}</div>
                    )}
                  </div>
                  {connectedIds.has(shop.id) ? (
                    <span className="text-xs text-green-600 font-medium flex items-center gap-1">
                      <Check className="w-3 h-3" /> Connected
                    </span>
                  ) : (
                    <Button 
                      size="sm" 
                      onClick={() => onConnect(shop)}
                      data-testid={`connect-shop-${shop.id}`}
                    >
                      Connect
                    </Button>
                  )}
                </div>
              ))
            ) : searchQuery ? (
              <div className="text-center py-8 text-slate-500">
                No shops found matching "{searchQuery}"
              </div>
            ) : (
              <div className="text-center py-8 text-slate-500">
                Enter a shop name to search
              </div>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default ShopSelector;
