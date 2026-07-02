import { useNavigate } from 'react-router-dom';
import { Sparkles, ChevronRight } from 'lucide-react';
import { motion } from 'framer-motion';

const AIAssistantPill = () => {
  const navigate = useNavigate();

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.5 }}
      className="px-6 py-6"
      data-testid="ai-assistant-section"
    >
      <motion.button
        onClick={() => navigate('/ask-ai')}
        whileTap={{ scale: 0.98 }}
        data-testid="ai-assistant-pill"
        className="w-full backdrop-blur-xl bg-gradient-to-r from-slate-900 to-slate-800 text-white rounded-2xl py-5 px-5 flex items-center justify-between shadow-[0_12px_40px_rgba(15,23,42,0.15)] border border-white/5 cursor-pointer hover:shadow-[0_16px_50px_rgba(15,23,42,0.2)] transition-shadow"
      >
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-br from-sky-400 to-blue-500 rounded-xl flex items-center justify-center shadow-lg shadow-sky-500/30">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <div className="text-left">
            <p className="text-base font-semibold tracking-wide">Ask AI Assistant</p>
            <p className="text-sm text-white/60">Fish care, diseases, tips & more</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sky-400 text-sm font-semibold bg-sky-500/10 px-3 py-1 rounded-full">24/7</span>
          <ChevronRight className="w-5 h-5 text-white/40" />
        </div>
      </motion.button>
    </motion.section>
  );
};

export default AIAssistantPill;
