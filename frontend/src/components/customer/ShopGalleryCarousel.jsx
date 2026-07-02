import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Play, Tag, Sparkles, Camera } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Default gallery items if none from API
const defaultGalleryItems = [
  {
    id: '1',
    type: 'image',
    category: 'showcase',
    title: 'Premium Planted Aquariums',
    subtitle: 'Transform your space',
    image_url: 'https://images.unsplash.com/photo-1636045466232-539c7bd7817e?w=800&q=80',
  },
  {
    id: '2',
    type: 'offer',
    category: 'offer',
    title: 'Monsoon Special',
    subtitle: '20% off on tank maintenance',
    image_url: 'https://images.unsplash.com/photo-1759827769158-bd8c86693d90?w=800&q=80',
  },
  {
    id: '3',
    type: 'image',
    category: 'showcase',
    title: 'Reef Tank Masterpiece',
    subtitle: 'Expert coral care',
    image_url: 'https://images.unsplash.com/photo-1691387824643-227cc84127cf?w=800&q=80',
  },
];

const ShopGalleryCarousel = () => {
  const navigate = useNavigate();
  const [galleryItems, setGalleryItems] = useState(defaultGalleryItems);
  const [currentIndex, setCurrentIndex] = useState(0);
  const scrollRef = useRef(null);
  const autoScrollRef = useRef(null);

  useEffect(() => {
    fetchGallery();
    return () => {
      if (autoScrollRef.current) clearInterval(autoScrollRef.current);
    };
  }, []);

  useEffect(() => {
    // Auto-scroll every 4 seconds
    autoScrollRef.current = setInterval(() => {
      setCurrentIndex((prev) => (prev + 1) % galleryItems.length);
    }, 4000);
    
    return () => {
      if (autoScrollRef.current) clearInterval(autoScrollRef.current);
    };
  }, [galleryItems.length]);

  useEffect(() => {
    // Scroll to current index
    if (scrollRef.current && galleryItems.length > 0) {
      const cardWidth = scrollRef.current.firstChild?.offsetWidth || 280;
      scrollRef.current.scrollTo({
        left: currentIndex * (cardWidth + 16),
        behavior: 'smooth'
      });
    }
  }, [currentIndex, galleryItems.length]);

  const fetchGallery = async () => {
    try {
      const response = await axios.get(`${API}/gallery`);
      if (response.data && response.data.length > 0) {
        const items = response.data.slice(0, 6).map(item => ({
          ...item,
          type: item.type || 'image',
          category: item.category || 'showcase',
          title: item.title || item.notes || 'Gallery',
          subtitle: item.subtitle || '',
        }));
        setGalleryItems(items.length > 0 ? items : defaultGalleryItems);
      }
    } catch (error) {
      console.error('Error fetching gallery:', error);
    }
  };

  const handleScroll = () => {
    if (scrollRef.current) {
      const cardWidth = scrollRef.current.firstChild?.offsetWidth || 280;
      const newIndex = Math.round(scrollRef.current.scrollLeft / (cardWidth + 16));
      if (newIndex !== currentIndex) {
        setCurrentIndex(newIndex);
        // Reset auto-scroll timer on manual scroll
        if (autoScrollRef.current) {
          clearInterval(autoScrollRef.current);
          autoScrollRef.current = setInterval(() => {
            setCurrentIndex((prev) => (prev + 1) % galleryItems.length);
          }, 4000);
        }
      }
    }
  };

  const getCategoryIcon = (category) => {
    switch (category) {
      case 'offer': return <Tag className="w-4 h-4" />;
      case 'video': return <Play className="w-4 h-4" />;
      case 'tip': return <Sparkles className="w-4 h-4" />;
      default: return <Camera className="w-4 h-4" />;
    }
  };

  const getCategoryColor = (category) => {
    switch (category) {
      case 'offer': return 'bg-rose-500';
      case 'video': return 'bg-purple-500';
      case 'tip': return 'bg-amber-500';
      default: return 'bg-sky-500';
    }
  };

  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5 }}
      className="pt-6"
      data-testid="shop-gallery-section"
    >
      {/* Section Header */}
      <div className="px-6 flex items-center justify-between mb-4">
        <div>
          <h2 className="text-lg font-bold text-slate-800 tracking-tight">Discover</h2>
          <p className="text-xs text-slate-400">Inspiration & offers</p>
        </div>
        <button
          onClick={() => navigate('/gallery')}
          data-testid="view-gallery-button"
          className="flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-slate-700 transition-colors"
        >
          View Gallery
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* Carousel */}
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="flex overflow-x-auto snap-x snap-mandatory hide-scrollbar pl-6 pr-6 gap-4 pb-2"
      >
        {galleryItems.map((item, index) => (
          <motion.div
            key={item.id}
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: index * 0.1 }}
            onClick={() => navigate('/gallery')}
            data-testid={`gallery-card-${item.id}`}
            className="w-[85vw] max-w-[320px] h-[200px] shrink-0 snap-center rounded-[2rem] overflow-hidden relative shadow-lg cursor-pointer active:scale-[0.98] transition-transform"
          >
            {/* Image */}
            <img
              src={item.image_url?.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${item.image_url}` : item.image_url}
              alt={item.title}
              className="w-full h-full object-cover"
              loading="lazy"
            />
            
            {/* Gradient Overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/20 to-transparent" />
            
            {/* Content */}
            <div className="absolute inset-0 p-5 flex flex-col justify-end text-white">
              {/* Category Badge */}
              <div className={`w-fit flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider mb-2 ${getCategoryColor(item.category)}`}>
                {getCategoryIcon(item.category)}
                {item.category}
              </div>
              
              <h3 className="text-lg font-bold leading-tight drop-shadow-lg">{item.title}</h3>
              {item.subtitle && (
                <p className="text-sm text-white/80 mt-1">{item.subtitle}</p>
              )}
            </div>
          </motion.div>
        ))}
      </div>

      {/* Dots Indicator */}
      <div className="flex justify-center gap-2 mt-4">
        {galleryItems.map((_, index) => (
          <div
            key={index}
            className={`h-1.5 rounded-full transition-all duration-300 ${
              index === currentIndex 
                ? 'w-6 bg-slate-800' 
                : 'w-1.5 bg-slate-300'
            }`}
          />
        ))}
      </div>
    </motion.section>
  );
};

export default ShopGalleryCarousel;
