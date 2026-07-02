import { useNavigate } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import { motion } from 'framer-motion';

const AIAssistantPill = () => {
  const navigate = useNavigate();

  return (
    <motion.button
      onClick={() => navigate('/ask-ai')}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.5, duration: 0.4 }}
      whileTap={{ scale: 0.98 }}
      data-testid="ai-assistant-pill"
      className="fixed bottom-24 left-4 right-4 max-w-md mx-auto backdrop-blur-xl bg-[#0F172A]/90 text-white rounded-full py-4 px-6 flex items-center justify-between shadow-[0_12px_40px_rgba(15,23,42,0.2)] border border-white/10 z-40 cursor-pointer"
    >
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 bg-sky-500/20 rounded-full flex items-center justify-center">
          <Sparkles className="w-5 h-5 text-sky-400" />
        </div>
        <div className="text-left">
          <p className="text-sm font-semibold tracking-wide">Ask AI Assistant</p>
          <p className="text-xs text-white/60">Fish care, diseases, tips & more</p>
        </div>
      </div>
      <div className="text-sky-400 text-sm font-medium">24/7</div>
    </motion.button>
  );
};

export default AIAssistantPill;
