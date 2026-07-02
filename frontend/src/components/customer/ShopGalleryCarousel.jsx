import { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Play, Tag, Sparkles, Camera, Image, Trophy, Gift, GraduationCap, PartyPopper } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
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

// Category configuration for different content types
const categoryConfig = {
  showcase: { icon: Camera, color: 'bg-sky-500', label: 'Showcase' },
  offer: { icon: Tag, color: 'bg-rose-500', label: 'Offer' },
  video: { icon: Play, color: 'bg-purple-500', label: 'Video' },
  tip: { icon: Sparkles, color: 'bg-amber-500', label: 'Tip' },
  before_after: { icon: Image, color: 'bg-teal-500', label: 'Before/After' },
  competition: { icon: Trophy, color: 'bg-orange-500', label: 'Competition' },
  educational: { icon: GraduationCap, color: 'bg-indigo-500', label: 'Learn' },
  festival: { icon: PartyPopper, color: 'bg-pink-500', label: 'Festival' },
  announcement: { icon: Gift, color: 'bg-emerald-500', label: 'News' },
};

const ShopGalleryCarousel = () => {
  const navigate = useNavigate();
  const [galleryItems, setGalleryItems] = useState(defaultGalleryItems);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const scrollRef = useRef(null);
  const autoScrollRef = useRef(null);
  const touchStartRef = useRef({ x: 0, time: 0 });
  const videoRefs = useRef({});

  useEffect(() => {
    fetchGallery();
    return () => {
      if (autoScrollRef.current) clearInterval(autoScrollRef.current);
    };
  }, []);

  // Auto-slide logic with pause support
  useEffect(() => {
    if (isPaused) {
      if (autoScrollRef.current) {
        clearInterval(autoScrollRef.current);
        autoScrollRef.current = null;
      }
      return;
    }

    autoScrollRef.current = setInterval(() => {
      setCurrentIndex((prev) => (prev + 1) % galleryItems.length);
    }, 4500); // 4.5 seconds for smooth transitions
    
    return () => {
      if (autoScrollRef.current) clearInterval(autoScrollRef.current);
    };
  }, [galleryItems.length, isPaused]);

  // Scroll to current index with smooth animation
  useEffect(() => {
    if (scrollRef.current && galleryItems.length > 0 && !isDragging) {
      const container = scrollRef.current;
      const cards = container.children;
      if (cards[currentIndex]) {
        const cardLeft = cards[currentIndex].offsetLeft;
        const containerPadding = 24; // px-6 = 24px
        container.scrollTo({
          left: cardLeft - containerPadding,
          behavior: 'smooth'
        });
      }
    }
  }, [currentIndex, galleryItems.length, isDragging]);

  const fetchGallery = async () => {
    try {
      const response = await axios.get(`${API}/gallery`);
      if (response.data && response.data.length > 0) {
        const items = response.data.slice(0, 8).map(item => ({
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

  // Touch/swipe handlers
  const handleTouchStart = useCallback((e) => {
    setIsPaused(true);
    setIsDragging(true);
    touchStartRef.current = {
      x: e.touches[0].clientX,
      time: Date.now()
    };
  }, []);

  const handleTouchMove = useCallback((e) => {
    // Allow native scroll during swipe
  }, []);

  const handleTouchEnd = useCallback((e) => {
    const touchEnd = e.changedTouches[0].clientX;
    const diff = touchStartRef.current.x - touchEnd;
    const timeDiff = Date.now() - touchStartRef.current.time;
    
    // Swipe detection: fast swipe or long drag
    if (Math.abs(diff) > 50 && timeDiff < 300) {
      if (diff > 0) {
        // Swipe left - next
        setCurrentIndex((prev) => (prev + 1) % galleryItems.length);
      } else {
        // Swipe right - previous
        setCurrentIndex((prev) => (prev - 1 + galleryItems.length) % galleryItems.length);
      }
    }
    
    setIsDragging(false);
    // Resume auto-scroll after 2 seconds
    setTimeout(() => setIsPaused(false), 2000);
  }, [galleryItems.length]);

  // Mouse handlers for desktop
  const handleMouseEnter = () => setIsPaused(true);
  const handleMouseLeave = () => setIsPaused(false);

  const handleScroll = useCallback(() => {
    if (scrollRef.current && !isDragging) {
      const container = scrollRef.current;
      const cards = container.children;
      const scrollLeft = container.scrollLeft;
      const containerPadding = 24;
      
      // Find the card closest to the left edge
      let closestIndex = 0;
      let closestDistance = Infinity;
      
      for (let i = 0; i < cards.length; i++) {
        const cardLeft = cards[i].offsetLeft - containerPadding;
        const distance = Math.abs(scrollLeft - cardLeft);
        if (distance < closestDistance) {
          closestDistance = distance;
          closestIndex = i;
        }
      }
      
      if (closestIndex !== currentIndex) {
        setCurrentIndex(closestIndex);
      }
    }
  }, [currentIndex, isDragging]);

  const goToSlide = (index) => {
    setCurrentIndex(index);
    setIsPaused(true);
    setTimeout(() => setIsPaused(false), 3000);
  };

  const handleItemClick = (item) => {
    // Future: Open full-screen viewer based on content type
    // For now, navigate to gallery
    navigate('/gallery', { state: { selectedItem: item } });
  };

  const getCategoryConfig = (category) => {
    return categoryConfig[category] || categoryConfig.showcase;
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
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
        className="flex overflow-x-auto snap-x snap-mandatory hide-scrollbar pl-6 pr-6 gap-4 pb-2"
        style={{ scrollSnapType: 'x mandatory' }}
      >
        {galleryItems.map((item, index) => {
          const config = getCategoryConfig(item.category);
          const CategoryIcon = config.icon;
          const isVideo = item.type === 'video';
          
          return (
            <motion.div
              key={item.id}
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: index * 0.1 }}
              onClick={() => handleItemClick(item)}
              data-testid={`gallery-card-${item.id}`}
              className="w-[85vw] max-w-[320px] h-[200px] shrink-0 snap-center rounded-[2rem] overflow-hidden relative shadow-lg cursor-pointer active:scale-[0.98] transition-transform"
              style={{ scrollSnapAlign: 'center' }}
            >
              {/* Image/Video Thumbnail */}
              {isVideo ? (
                <div className="relative w-full h-full">
                  {item.thumbnail_url ? (
                    <img
                      src={item.thumbnail_url?.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${item.thumbnail_url}` : item.thumbnail_url}
                      alt={item.title}
                      className="w-full h-full object-cover"
                      loading="lazy"
                    />
                  ) : (
                    <img
                      src={item.image_url?.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${item.image_url}` : item.image_url}
                      alt={item.title}
                      className="w-full h-full object-cover"
                      loading="lazy"
                    />
                  )}
                  {/* Play button overlay for videos */}
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-16 h-16 bg-black/50 backdrop-blur-sm rounded-full flex items-center justify-center">
                      <Play className="w-8 h-8 text-white ml-1" fill="white" />
                    </div>
                  </div>
                </div>
              ) : (
                <img
                  src={item.image_url?.startsWith('/api') ? `${process.env.REACT_APP_BACKEND_URL}${item.image_url}` : item.image_url}
                  alt={item.title}
                  className="w-full h-full object-cover"
                  loading="lazy"
                />
              )}
              
              {/* Gradient Overlay */}
              <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/20 to-transparent" />
              
              {/* Content */}
              <div className="absolute inset-0 p-5 flex flex-col justify-end text-white">
                {/* Category Badge */}
                <div className={`w-fit flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider mb-2 ${config.color}`}>
                  <CategoryIcon className="w-3.5 h-3.5" />
                  {config.label}
                </div>
                
                <h3 className="text-lg font-bold leading-tight drop-shadow-lg">{item.title}</h3>
                {item.subtitle && (
                  <p className="text-sm text-white/80 mt-1">{item.subtitle}</p>
                )}
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Dots Indicator */}
      <div className="flex justify-center gap-2 mt-4">
        {galleryItems.map((_, index) => (
          <button
            key={index}
            onClick={() => goToSlide(index)}
            data-testid={`gallery-dot-${index}`}
            className={`h-2 rounded-full transition-all duration-300 ${
              index === currentIndex 
                ? 'w-6 bg-slate-800' 
                : 'w-2 bg-slate-300 hover:bg-slate-400'
            }`}
            aria-label={`Go to slide ${index + 1}`}
          />
        ))}
      </div>
    </motion.section>
  );
};

export default ShopGalleryCarousel;
