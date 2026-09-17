import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import { 
  ArrowLeft, 
  Camera, 
  Plus,
  Upload,
  Trash2,
  Pencil,
  Check,
  X
} from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { Switch } from '@/components/ui/switch';
import { apiError } from '@/lib/apiError';
import { useAppBack } from '@/hooks/useAppBack';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const BASE = process.env.REACT_APP_BACKEND_URL;

const AdminGalleryPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const back = useAppBack();
  const [photos, setPhotos] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadNotes, setUploadNotes] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editNotes, setEditNotes] = useState('');

  useEffect(() => {
    fetchGallery();
  }, []);

  const fetchGallery = async () => {
    try {
      const response = await axios.get(`${API}/admin/gallery`, { headers: getAuthHeaders() });
      setPhotos(response.data);
    } catch (error) {
      console.error('Error fetching gallery:', error);
    }
    setIsLoading(false);
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('notes', uploadNotes);
      
      await axios.post(`${API}/admin/gallery`, formData, {
        headers: { ...getAuthHeaders(), 'Content-Type': 'multipart/form-data' }
      });
      
      toast.success('Photo uploaded!');
      setUploadNotes('');
      fetchGallery();
    } catch (error) {
      toast.error(apiError(error, 'Failed to upload photo'));
    }
    setIsUploading(false);
    // Reset input
    e.target.value = '';
  };

  const handleEdit = async (id) => {
    try {
      await axios.put(`${API}/admin/gallery/${id}`, { notes: editNotes }, {
        headers: getAuthHeaders()
      });
      toast.success('Updated!');
      setEditingId(null);
      fetchGallery();
    } catch (error) {
      toast.error('Failed to update');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this photo?')) return;
    try {
      await axios.delete(`${API}/admin/gallery/${id}`, {
        headers: getAuthHeaders()
      });
      toast.success('Photo deleted');
      fetchGallery();
    } catch (error) {
      toast.error('Failed to delete');
    }
  };

  const getImageUrl = (url) => {
    if (!url) return '';
    return url.startsWith('/api') ? `${BASE}${url}` : url;
  };

  const updateDisplay = async (photo, update) => {
    try { await axios.put(`${API}/admin/gallery/${photo.id}`, update, { headers: getAuthHeaders() }); await fetchGallery(); }
    catch (error) { toast.error(apiError(error)); }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-4 py-3 flex items-center gap-3">
          <Button variant="ghost" size="icon" data-testid="back-btn" onClick={back}>
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-2 flex-1">
            <div className="w-9 h-9 bg-rose-500 rounded-xl flex items-center justify-center shadow-lg shadow-rose-500/30">
              <Camera className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-lg font-bold text-slate-900">Gallery</h1>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-4 space-y-6">
        {/* Upload Section */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white rounded-xl p-5 border border-slate-200"
        >
          <h2 className="font-heading text-base font-semibold text-slate-900 mb-4">Upload Photo</h2>
          
          <div className="space-y-3">
            <Textarea
              data-testid="gallery-upload-notes"
              placeholder="Add description / notes for this photo..."
              value={uploadNotes}
              onChange={(e) => setUploadNotes(e.target.value)}
              className="min-h-[60px]"
            />
            
            <label className={`flex items-center justify-center gap-2 px-4 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all w-full ${
              isUploading 
                ? 'bg-slate-100 text-slate-400 cursor-not-allowed' 
                : 'bg-rose-50 text-rose-700 hover:bg-rose-100 border border-rose-200'
            }`}>
              <Upload className="w-4 h-4" />
              {isUploading ? 'Uploading...' : 'Choose Photo & Upload'}
              <input
                type="file"
                accept="image/*"
                onChange={handleUpload}
                disabled={isUploading}
                className="hidden"
                data-testid="gallery-upload-input"
              />
            </label>
          </div>
        </motion.div>

        {/* Gallery Grid */}
        <div>
          <h2 className="font-heading text-base font-semibold text-slate-900 mb-3">
            All Photos ({photos.length})
          </h2>
          
          {isLoading ? (
            <div className="grid grid-cols-2 gap-3">
              {[...Array(4)].map((_, i) => (
                <Skeleton key={i} className="aspect-square rounded-xl" />
              ))}
            </div>
          ) : photos.length === 0 ? (
            <div className="text-center py-12 text-slate-500">
              <Camera className="w-12 h-12 mx-auto text-slate-300 mb-3" />
              <p>No photos uploaded yet</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {photos.map((photo) => (
                <motion.div
                  key={photo.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  data-testid={`admin-gallery-${photo.id}`}
                  className="bg-white rounded-xl border border-slate-200 overflow-hidden"
                >
                  <img
                    src={getImageUrl(photo.image_url)}
                    alt={photo.notes || 'Gallery'}
                    className="w-full aspect-[4/3] object-contain bg-slate-100"
                    loading="lazy"
                  />
                  
                  <div className="p-3">
                    <div className="flex flex-wrap gap-3 items-center mb-4"><label className="flex gap-2 items-center text-sm">Visible<Switch data-testid={`gallery-visible-${photo.id}`} checked={photo.is_active !== false} onCheckedChange={value => updateDisplay(photo, { is_active: value })} /></label><label className="flex gap-2 items-center text-sm">Order<Input aria-label="Display order" data-testid={`gallery-order-${photo.id}`} className="w-20" type="number" min="0" defaultValue={photo.display_order || 0} key={`${photo.id}-${photo.display_order}`} onBlur={e => { const n = Number(e.target.value); if (Number.isInteger(n) && n >= 0 && n !== (photo.display_order || 0)) updateDisplay(photo, { display_order: n }); }} /></label></div>
                    {editingId === photo.id ? (
                      <div className="space-y-2">
                        <Input
                          value={editNotes}
                          onChange={(e) => setEditNotes(e.target.value)}
                          placeholder="Description..."
                          data-testid={`edit-notes-${photo.id}`}
                        />
                        <div className="flex gap-2">
                          <Button data-testid={`save-gallery-caption-${photo.id}`} size="sm" onClick={() => handleEdit(photo.id)} className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-full h-8 text-xs">
                            <Check className="w-3 h-3 mr-1" /> Save
                          </Button>
                          <Button data-testid={`cancel-gallery-caption-${photo.id}`} size="sm" variant="outline" onClick={() => setEditingId(null)} className="rounded-full h-8 text-xs">
                            <X className="w-3 h-3" />
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <>
                        <p className="text-sm text-slate-600 mb-2 line-clamp-2">{photo.notes || 'No description'}</p>
                        <div className="flex gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            data-testid={`edit-gallery-${photo.id}-btn`}
                            onClick={() => { setEditingId(photo.id); setEditNotes(photo.notes || ''); }}
                            className="flex-1 rounded-full h-8 text-xs"
                          >
                            <Pencil className="w-3 h-3 mr-1" /> Edit
                          </Button>
                          <Button
                            size="sm"
                            variant="destructive"
                            data-testid={`delete-gallery-${photo.id}-btn`}
                            onClick={() => handleDelete(photo.id)}
                            className="rounded-full h-8 text-xs"
                          >
                            <Trash2 className="w-3 h-3" />
                          </Button>
                        </div>
                      </>
                    )}
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AdminGalleryPage;
