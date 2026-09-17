import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Play } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { useShop } from '@/context/ShopContext';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Default gallery items if none from API
const defaultGalleryItems = [
  {
    id: '1',
    type: 'image',
    title: 'Premium Planted Aquariums',
    image_url: 'https://images.unsplash.com/photo-1636045466232-539c7bd7817e?w=800&q=80',
  },
  {
    id: '2',
    type: 'image',
    title: 'Monsoon Special - 20% Off',
    image_url: 'https://images.unsplash.com/photo-1759827769158-bd8c86693d90?w=800&q=80',
  },
  {
    id: '3',
    type: 'image',
    title: 'Reef Tank Masterpiece',
    image_url: 'https://images.unsplash.com/photo-1691387824643-227cc84127cf?w=800&q=80',
  },
];

const ShopGalleryCarousel = () => {
  const navigate = useNavigate();
  const { currentShopId } = useShop();
  const [galleryItems, setGalleryItems] = useState(defaultGalleryItems);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);
  const autoSlideRef = useRef(null);
  const touchStartX = useRef(0);
  const touchEndX = useRef(0);

  useEffect(() => {
    fetchGallery();
  }, [currentShopId]);

  // Auto-slide timer - simple and reliable
  useEffect(() => {
    if (isPaused || galleryItems.length <= 1) {
      return;
    }

    autoSlideRef.current = setInterval(() => {
      setCurrentIndex(prev => (prev + 1) % galleryItems.length);
    }, 4000);

    return () => {
      if (autoSlideRef.current) {
        clearInterval(autoSlideRef.current);
      }
    };
  }, [isPaused, galleryItems.length]);

  const fetchGallery = async () => {
    try {
      const headers = {};
      if (currentShopId) {
        headers['X-Shop-Id'] = currentShopId;
      }
      const response = await axios.get(`${API}/gallery`, { headers });
      if (response.data && response.data.length > 0) {
        const items = response.data.slice(0, 6).map(item => ({
          id: item.id,
          type: item.type || 'image',
          title: item.title || item.notes || '',
          image_url: item.image_url,
          video_url: item.video_url,
          thumbnail_url: item.thumbnail_url,
        }));
        setGalleryItems(items.length > 0 ? items : defaultGalleryItems);
      }
    } catch (error) {
      console.error('Error fetching gallery:', error);
    }
  };

  const handleTouchStart = (e) => {
    setIsPaused(true);
    touchStartX.current = e.touches[0].clientX;
  };

  const handleTouchMove = (e) => {
    touchEndX.current = e.touches[0].clientX;
  };

  const handleTouchEnd = () => {
    const diff = touchStartX.current - touchEndX.current;
    const threshold = 50;

    if (Math.abs(diff) > threshold) {
      if (diff > 0) {
        // Swipe left - next
        setCurrentIndex(prev => (prev + 1) % galleryItems.length);
      } else {
        // Swipe right - previous
        setCurrentIndex(prev => (prev - 1 + galleryItems.length) % galleryItems.length);
      }
    }

    // Resume auto-slide after 3 seconds
    setTimeout(() => setIsPaused(false), 3000);
  };

  const goToSlide = (index) => {
    setCurrentIndex(index);
    setIsPaused(true);
    setTimeout(() => setIsPaused(false), 3000);
  };

  const handleItemClick = (item) => {
    navigate('/gallery', { state: { selectedItem: item } });
  };

  const getImageUrl = (url) => {
    if (!url) return '';
    return url.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${url}` : url;
  };

  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="pt-4"
      data-testid="shop-gallery-section"
    >
      {/* Section Header */}
      <div className="px-6 flex items-center justify-between mb-3">
        <h2 className="text-base font-bold text-slate-800">Discover</h2>
        <button
          onClick={() => navigate('/gallery')}
          data-testid="view-gallery-button"
          className="flex items-center gap-0.5 text-sm font-medium text-slate-500 hover:text-slate-700"
        >
          View All
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* Carousel Container */}
      <div 
        className="relative px-6 overflow-hidden"
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        onMouseEnter={() => setIsPaused(true)}
        onMouseLeave={() => setIsPaused(false)}
      >
        <div 
          className="flex transition-transform duration-500 ease-out"
          style={{ transform: `translateX(-${currentIndex * 100}%)` }}
        >
          {galleryItems.map((item) => {
            const isVideo = item.type === 'video';
            
            return (
              <div
                key={item.id}
                onClick={() => handleItemClick(item)}
                data-testid={`gallery-card-${item.id}`}
                className="w-full shrink-0 cursor-pointer"
              >
                <div className="relative aspect-[16/9] rounded-2xl overflow-hidden shadow-md">
                  {isVideo ? (
                    <>
                      <img
                        src={getImageUrl(item.thumbnail_url || item.image_url)}
                        alt={item.title}
                        className="w-full h-full object-cover"
                        loading="lazy"
                      />
                      <div className="absolute inset-0 flex items-center justify-center bg-black/20">
                        <div className="w-14 h-14 bg-white/90 rounded-full flex items-center justify-center shadow-lg">
                          <Play className="w-6 h-6 text-slate-800 ml-1" fill="currentColor" />
                        </div>
                      </div>
                    </>
                  ) : (
                    <img
                      src={getImageUrl(item.image_url)}
                      alt={item.title}
                      className="w-full h-full object-cover"
                      loading="lazy"
                    />
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Dots Indicator */}
      {galleryItems.length > 1 && (
        <div className="flex justify-center gap-1.5 mt-3">
          {galleryItems.map((_, index) => (
            <button
              key={index}
              onClick={() => goToSlide(index)}
              data-testid={`gallery-dot-${index}`}
              className={`h-1.5 rounded-full transition-all duration-300 ${
                index === currentIndex 
                  ? 'w-5 bg-slate-700' 
                  : 'w-1.5 bg-slate-300'
              }`}
              aria-label={`Go to slide ${index + 1}`}
            />
          ))}
        </div>
      )}
    </motion.section>
  );
};

export default ShopGalleryCarousel;
