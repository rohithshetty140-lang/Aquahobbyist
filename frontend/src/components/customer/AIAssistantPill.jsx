import { useNavigate } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import { motion } from 'framer-motion';

const AIAssistantPill = () => {
  const navigate = useNavigate();

  const handleClick = () => {
    navigate('/ask-ai');
  };

  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4 }}
      className="px-6 py-4"
      data-testid="ai-assistant-section"
    >
      <button
        onClick={handleClick}
        data-testid="ai-assistant-pill"
        className="w-full bg-slate-900 hover:bg-slate-800 active:bg-slate-950 text-white rounded-xl py-3 px-4 flex items-center gap-3 shadow-sm transition-colors cursor-pointer"
      >
        <div className="w-9 h-9 bg-sky-500/20 rounded-lg flex items-center justify-center shrink-0">
          <Sparkles className="w-5 h-5 text-sky-400" />
        </div>
        <div className="flex-1 text-left min-w-0">
          <p className="text-sm font-semibold">Ask AI Assistant</p>
          <p className="text-xs text-white/50 truncate">Fish care, diseases & tips</p>
        </div>
        <span className="text-xs font-medium text-sky-400 bg-sky-500/10 px-2 py-1 rounded-md shrink-0">24/7</span>
      </button>
    </motion.section>
  );
};

export default AIAssistantPill;
