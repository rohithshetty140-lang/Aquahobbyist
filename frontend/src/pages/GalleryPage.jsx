import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { ArrowLeft, Camera, X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const BASE = process.env.REACT_APP_BACKEND_URL;

const LazyImage = ({ src, alt, className, onClick }) => {
  const [loaded, setLoaded] = useState(false);
  const imgRef = useRef(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && imgRef.current) {
          imgRef.current.src = src;
          observer.disconnect();
        }
      },
      { rootMargin: '200px' }
    );
    if (imgRef.current) observer.observe(imgRef.current);
    return () => observer.disconnect();
  }, [src]);

  return (
    <div className={`relative ${className}`} onClick={onClick}>
      {!loaded && <Skeleton className="absolute inset-0 rounded-xl" />}
      <img
        ref={imgRef}
        alt={alt}
        onLoad={() => setLoaded(true)}
        className={`w-full h-full object-cover rounded-xl transition-opacity duration-500 ${loaded ? 'opacity-100' : 'opacity-0'}`}
      />
    </div>
  );
};

const GalleryPage = () => {
  const navigate = useNavigate();
  const [photos, setPhotos] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedPhoto, setSelectedPhoto] = useState(null);

  useEffect(() => {
    fetchGallery();
  }, []);

  const fetchGallery = async () => {
    try {
      const response = await axios.get(`${API}/gallery`);
      setPhotos(response.data);
    } catch (error) {
      console.error('Error fetching gallery:', error);
    }
    setIsLoading(false);
  };

  const getImageUrl = (url) => {
    if (!url) return '';
    return url.startsWith('/api') ? `${BASE}${url}` : url;
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-4xl mx-auto px-4 py-3 flex items-center gap-3">
          <Button variant="ghost" size="icon" data-testid="back-btn" onClick={() => navigate('/')}>
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-2">
            <div className="w-9 h-9 bg-rose-500 rounded-xl flex items-center justify-center shadow-lg shadow-rose-500/30">
              <Camera className="w-5 h-5 text-white" />
            </div>
            <h1 className="font-heading text-lg font-bold text-slate-900">Photos</h1>
          </div>
        </div>
      </header>

      <div className="max-w-4xl mx-auto p-4">
        {isLoading ? (
          <div className="grid grid-cols-2 gap-3">
            {[...Array(6)].map((_, i) => (
              <Skeleton key={i} className="aspect-square rounded-xl" />
            ))}
          </div>
        ) : photos.length === 0 ? (
          <div className="text-center py-16">
            <Camera className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <h2 className="text-lg font-medium text-slate-600 mb-2">No Photos Yet</h2>
            <p className="text-sm text-slate-400">Our setup & maintenance gallery is coming soon</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {photos.map((photo, idx) => (
              <motion.div
                key={photo.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.05 }}
                data-testid={`gallery-photo-${photo.id}`}
                className="group cursor-pointer"
                onClick={() => setSelectedPhoto(photo)}
              >
                <LazyImage
                  src={getImageUrl(photo.image_url)}
                  alt={photo.notes || 'Gallery photo'}
                  className="aspect-square overflow-hidden rounded-xl shadow-sm group-hover:shadow-md transition-shadow"
                />
                {photo.notes && (
                  <p className="text-xs text-slate-500 mt-1.5 line-clamp-2 px-1">{photo.notes}</p>
                )}
              </motion.div>
            ))}
          </div>
        )}
      </div>

      {/* Lightbox */}
      <AnimatePresence>
        {selectedPhoto && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/90 z-50 flex items-center justify-center p-4"
            onClick={() => setSelectedPhoto(null)}
          >
            <Button
              variant="ghost"
              size="icon"
              data-testid="lightbox-close-btn"
              className="absolute top-4 right-4 text-white hover:bg-white/20 z-10"
              onClick={() => setSelectedPhoto(null)}
            >
              <X className="w-6 h-6" />
            </Button>
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              className="max-w-2xl w-full"
              onClick={(e) => e.stopPropagation()}
            >
              <img
                src={getImageUrl(selectedPhoto.image_url)}
                alt={selectedPhoto.notes || 'Gallery photo'}
                className="w-full max-h-[70vh] object-contain rounded-xl"
              />
              {selectedPhoto.notes && (
                <p className="text-white text-center mt-4 text-sm">{selectedPhoto.notes}</p>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default GalleryPage;
