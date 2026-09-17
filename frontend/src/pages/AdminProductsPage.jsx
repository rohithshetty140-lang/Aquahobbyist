import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  Package,
  Plus,
  Edit,
  Trash2,
  Save,
  Image,
  Upload,
  Camera
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { apiError } from '@/lib/apiError';
import { useAppBack } from '@/hooks/useAppBack';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AdminProductsPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const back = useAppBack();
  const [isLoading, setIsLoading] = useState(true);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [categoryId, setCategoryId] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  
  // Dialog state
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  
  // Form state
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [price, setPrice] = useState('');
  const [category, setCategory] = useState('General');
  const [imageUrl, setImageUrl] = useState('');
  const [imagePreview, setImagePreview] = useState('');
  const [stock, setStock] = useState('');
  const [isActive, setIsActive] = useState(true);
  
  // Delete confirmation
  const [deleteDialog, setDeleteDialog] = useState(false);
  const [productToDelete, setProductToDelete] = useState(null);

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/admin/products`, {
        headers: getAuthHeaders()
      });
      setProducts(response.data);
      const result = await axios.get(`${API}/admin/categories`, { headers: getAuthHeaders() });
      setCategories(result.data);
    } catch (error) {
      console.error('Error fetching products:', error);
      toast.error('Failed to load products');
    }
    setIsLoading(false);
  };

  const resetForm = () => {
    setName('');
    setDescription('');
    setPrice('');
    setCategory('General');
    setCategoryId('');
    setImageUrl('');
    setImagePreview('');
    setStock('');
    setIsActive(true);
    setEditingProduct(null);
  };

  const openAddDialog = () => {
    resetForm();
    setDialogOpen(true);
  };

  const openEditDialog = (product) => {
    setEditingProduct(product);
    setName(product.name);
    setDescription(product.description);
    setPrice(product.price.toString());
    setCategory(product.category || 'General');
    setCategoryId(product.category_id || '');
    setImageUrl(product.image_url || '');
    setImagePreview(product.image_url ? (product.image_url.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${product.image_url}` : product.image_url) : '');
    setStock(product.stock?.toString() || '0');
    setIsActive(product.is_active !== false);
    setDialogOpen(true);
  };

  const handleImageUpload = async (file) => {
    if (!file) return;
    
    // Validate file type
    if (!file.type.startsWith('image/')) {
      toast.error('Please select an image file');
      return;
    }
    
    // Validate file size (max 5MB)
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image must be less than 5MB');
      return;
    }

    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      
      const response = await axios.post(`${API}/upload/image`, formData, {
        headers: {
          ...getAuthHeaders(),
          'Content-Type': 'multipart/form-data'
        }
      });
      
      setImageUrl(response.data.url);
      setImagePreview(`${process.env.REACT_APP_BACKEND_URL}${response.data.url}`);
      toast.success('Image uploaded!');
    } catch (error) {
      console.error('Upload error:', error);
      toast.error('Failed to upload image');
    }
    setIsUploading(false);
  };

  const saveProduct = async () => {
    if (!name.trim() || !price) {
      toast.error('Please fill in name and price');
      return;
    }
    if (!editingProduct && !categoryId) { toast.error('Create or select a product category first'); return; }
    if (Number(price) < 0 || !Number.isInteger(Number(stock || 0)) || Number(stock || 0) < 0) { toast.error('Price and whole-number stock must be non-negative'); return; }

    setIsSaving(true);
    try {
      const productData = {
        name: name.trim(),
        description: description.trim(),
        price: parseFloat(price),
        category: categories.find(c => c.id === categoryId)?.name || category.trim() || 'General',
        category_id: categoryId || null,
        image_url: imageUrl.trim() || null,
        stock: parseInt(stock) || 0,
        is_active: isActive
      };

      if (editingProduct) {
        await axios.put(`${API}/admin/products/${editingProduct.id}`, productData, {
          headers: getAuthHeaders()
        });
        toast.success('Product updated!');
      } else {
        await axios.post(`${API}/admin/products`, productData, {
          headers: getAuthHeaders()
        });
        toast.success('Product added!');
      }
      
      setDialogOpen(false);
      resetForm();
      fetchProducts();
    } catch (error) {
      console.error('Error saving product:', error);
      toast.error(apiError(error, 'Failed to save product'));
    }
    setIsSaving(false);
  };

  const confirmDelete = (product) => {
    setProductToDelete(product);
    setDeleteDialog(true);
  };

  const deleteProduct = async () => {
    if (!productToDelete) return;
    
    try {
      await axios.delete(`${API}/admin/products/${productToDelete.id}`, {
        headers: getAuthHeaders()
      });
      toast.success('Product deleted');
      setDeleteDialog(false);
      setProductToDelete(null);
      fetchProducts();
    } catch (error) {
      console.error('Error deleting product:', error);
      toast.error('Failed to delete product');
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-pulse text-sky-600">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-4 py-4 flex flex-wrap gap-3 items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              data-testid="back-btn"
              onClick={back}
              className="text-slate-600"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-emerald-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-600/30">
                <Package className="w-5 h-5 text-white" />
              </div>
              <h1 className="font-heading text-xl font-bold text-slate-900">Product Store</h1>
            </div>
          </div>
          <Button
            data-testid="add-product-btn"
            onClick={openAddDialog}
            className="bg-emerald-600 hover:bg-emerald-700 rounded-full"
          >
            <Plus className="w-4 h-4 mr-2" /> Add Product
          </Button>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-6">
        <div className="flex flex-wrap gap-3 mb-6"><select data-testid="product-category-filter" aria-label="Filter by category" value={categoryFilter} onChange={e => setCategoryFilter(e.target.value)} className="border rounded-md p-2 bg-white min-w-0 max-w-full flex-1"><option value="">All categories</option>{[...new Set(products.map(p => p.category).filter(Boolean))].map(c => <option key={c} value={c}>{c}</option>)}</select><Button variant="outline" data-testid="manage-product-categories" onClick={() => navigate('/shop/categories')}>Manage categories</Button></div>
        {products.length === 0 ? (
          <div className="text-center py-16">
            <Package className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <h2 className="text-xl font-medium text-slate-600 mb-2">No products yet</h2>
            <p className="text-slate-500 mb-4">Add your first product to start selling</p>
            <Button onClick={openAddDialog} className="bg-emerald-600 hover:bg-emerald-700">
              <Plus className="w-4 h-4 mr-2" /> Add First Product
            </Button>
          </div>
        ) : (
          <div className="grid gap-4">
            {products.filter(p => !categoryFilter || p.category === categoryFilter).map((product, index) => (
              <motion.div
                key={product.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className={`bg-white rounded-xl p-4 border border-slate-200 ${
                  !product.is_active ? 'opacity-60' : ''
                }`}
              >
                <div className="flex items-start gap-4">
                  {/* Product Image */}
                  <div className="w-20 h-20 bg-slate-100 rounded-lg flex items-center justify-center overflow-hidden flex-shrink-0">
                    {product.image_url ? (
                      <img 
                        src={product.image_url} 
                        alt={product.name}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <Image className="w-8 h-8 text-slate-300" />
                    )}
                  </div>
                  
                  {/* Product Info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0 flex-1 basis-28">
                        <h3 className="font-medium text-slate-900 break-words" data-testid={`product-name-${product.id}`}>{product.name}</h3>
                        <p className="text-sm text-slate-500 line-clamp-2">{product.description}</p>
                      </div>
                      <div className="text-right flex-shrink-0">
                        <p className="font-bold text-emerald-600">₹{product.price}</p>
                        <p className="text-xs text-slate-400">Stock: {product.stock || 0}</p>
                      </div>
                    </div>
                    
                    <div className="flex flex-wrap gap-2 items-center justify-between mt-3">
                      <div className="flex flex-wrap min-w-0 items-center gap-2">
                        <span className="px-2 py-1 bg-slate-100 text-slate-600 text-xs rounded-full break-words max-w-full" data-testid={`product-category-${product.id}`}>
                          {product.category}
                        </span>
                        {!product.is_active && (
                          <span className="px-2 py-1 bg-red-100 text-red-600 text-xs rounded-full">
                            Inactive
                          </span>
                        )}
                      </div>
                      
                      <div className="flex items-center gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          data-testid={`edit-product-${product.id}-btn`}
                          onClick={() => openEditDialog(product)}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          data-testid={`delete-product-${product.id}-btn`}
                          onClick={() => confirmDelete(product)}
                          className="text-red-500 hover:text-red-700"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>

      {/* Add/Edit Product Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{editingProduct ? 'Edit Product' : 'Add Product'}</DialogTitle>
            <DialogDescription>
              {editingProduct ? 'Update product details' : 'Add a new product to your store'}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Product Name *</Label>
              <Input
                data-testid="product-name-input"
                placeholder="e.g., Premium Fish Food"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea
                data-testid="product-description-input"
                placeholder="Describe your product..."
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Price (₹) *</Label>
                <Input
                  data-testid="product-price-input"
                  type="number"
                  placeholder="199"
                  value={price}
                  onChange={(e) => setPrice(e.target.value)}
                />
              </div>
              
              <div className="space-y-2">
                <Label>Stock</Label>
                <Input
                  data-testid="product-stock-input"
                  type="number"
                  placeholder="10"
                  value={stock}
                  onChange={(e) => setStock(e.target.value)}
                />
              </div>
            </div>
            
            <div className="space-y-2">
              <Label>Category</Label>
              <select data-testid="product-category-input" aria-label="Product category" value={categoryId} onChange={e => setCategoryId(e.target.value)} className="border rounded-md p-3 bg-white w-full min-w-0"><option value="" disabled={!editingProduct}>{editingProduct && !categoryId ? `${category} (existing)` : 'Select category'}</option>{categories.filter(c => c.is_active || c.id === categoryId).map(c => <option key={c.id} value={c.id}>{c.name}{!c.is_active ? ' (inactive)' : ''}</option>)}</select>
            </div>
            
            {/* Image Upload */}
            <div className="space-y-2">
              <Label>Product Image</Label>
              
              {/* Image Preview */}
              {imagePreview && (
                <div className="w-24 h-24 bg-slate-100 rounded-lg overflow-hidden mb-2">
                  <img src={imagePreview} alt="Preview" className="w-full h-full object-cover" />
                </div>
              )}
              
              {/* Upload Buttons */}
              <div className="flex gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => handleImageUpload(e.target.files?.[0])}
                />
                <input
                  ref={cameraInputRef}
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="hidden"
                  onChange={(e) => handleImageUpload(e.target.files?.[0])}
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isUploading}
                  data-testid="upload-gallery-btn"
                >
                  <Upload className="w-4 h-4 mr-1" /> Gallery
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => cameraInputRef.current?.click()}
                  disabled={isUploading}
                  data-testid="upload-camera-btn"
                >
                  <Camera className="w-4 h-4 mr-1" /> Camera
                </Button>
              </div>
              {isUploading && <p className="text-sm text-slate-500">Uploading...</p>}
              
              {/* Manual URL Input */}
              <Input
                data-testid="product-image-input"
                placeholder="Or paste image URL"
                value={imageUrl}
                onChange={(e) => {
                  setImageUrl(e.target.value);
                  setImagePreview(e.target.value);
                }}
                className="mt-2"
              />
            </div>
            
            <div className="flex items-center justify-between py-2">
              <div>
                <p className="font-medium text-slate-800">Active</p>
                <p className="text-sm text-slate-500">Show in customer store</p>
              </div>
              <Switch
                data-testid="product-active-switch"
                checked={isActive}
                onCheckedChange={setIsActive}
              />
            </div>
          </div>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              data-testid="save-product-btn"
              onClick={saveProduct}
              disabled={isSaving}
              className="bg-emerald-600 hover:bg-emerald-700"
            >
              {isSaving ? 'Saving...' : <><Save className="w-4 h-4 mr-2" /> Save</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteDialog} onOpenChange={setDeleteDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Delete Product</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete "{productToDelete?.name}"? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialog(false)}>
              Cancel
            </Button>
            <Button
              data-testid="confirm-delete-btn"
              onClick={deleteProduct}
              className="bg-red-600 hover:bg-red-700"
            >
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminProductsPage;
