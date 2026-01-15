import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import { toast } from 'sonner';
import { ArrowLeft, Send, Sparkles, AlertCircle } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AskAIPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      type: 'ai',
      text: "Hello! I'm Aqua Intelligence™, your fish care assistant. Ask me anything about aquarium care, fish health, feeding, or maintenance. How can I help you today?"
    }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    // Scroll to bottom when messages change
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async () => {
    const message = input.trim();
    if (!message || isLoading) return;

    // Add user message
    const userMessage = {
      id: `user-${Date.now()}`,
      type: 'user',
      text: message
    };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await axios.post(`${API}/chat`, {
        message
      }, {
        headers: getAuthHeaders()
      });

      const aiMessage = {
        id: `ai-${Date.now()}`,
        type: 'ai',
        text: response.data.response
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      console.error('Chat error:', error);
      toast.error('Unable to get response. Please try again.');
      const errorMessage = {
        id: `error-${Date.now()}`,
        type: 'ai',
        text: "I'm sorry, I couldn't process your request. Please try again."
      };
      setMessages(prev => [...prev, errorMessage]);
    }
    setIsLoading(false);
    inputRef.current?.focus();
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const suggestedQuestions = [
    "How often should I feed my fish?",
    "Best fish for beginners?",
    "How to clean my tank?",
    "Why is my water cloudy?"
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50 flex flex-col">
      {/* Header */}
      <header className="sticky top-0 bg-white/90 backdrop-blur-lg border-b border-slate-100 z-20">
        <div className="max-w-lg mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            data-testid="back-btn"
            onClick={() => navigate('/')}
            className="text-slate-600"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex items-center gap-3 flex-1">
            <div className="w-10 h-10 bg-emerald-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-600/30">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-heading font-semibold text-slate-900">Aqua Intelligence™</h1>
              <p className="text-xs text-slate-500">Fish Care AI Assistant</p>
            </div>
          </div>
        </div>
      </header>

      {/* Chat Area */}
      <ScrollArea className="flex-1 p-6" ref={scrollRef}>
        <div className="max-w-lg mx-auto space-y-4">
          <AnimatePresence>
            {messages.map((msg, index) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: index === messages.length - 1 ? 0.1 : 0 }}
                className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  data-testid={`chat-message-${msg.type}`}
                  className={`max-w-[85%] px-4 py-3 ${
                    msg.type === 'user'
                      ? 'bg-sky-600 text-white rounded-2xl rounded-br-sm'
                      : 'bg-white text-slate-800 rounded-2xl rounded-bl-sm border border-slate-200'
                  }`}
                >
                  <p className="text-sm whitespace-pre-wrap">{msg.text}</p>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {isLoading && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex justify-start"
            >
              <div className="bg-white text-slate-800 rounded-2xl rounded-bl-sm border border-slate-200 px-4 py-3">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-sky-600 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                  <div className="w-2 h-2 bg-sky-600 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                  <div className="w-2 h-2 bg-sky-600 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              </div>
            </motion.div>
          )}

          {/* Suggested Questions - only show at start */}
          {messages.length === 1 && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="space-y-2 mt-6"
            >
              <p className="text-sm text-slate-500 text-center">Try asking:</p>
              <div className="flex flex-wrap gap-2 justify-center">
                {suggestedQuestions.map((q, i) => (
                  <button
                    key={i}
                    data-testid={`suggested-question-${i}`}
                    onClick={() => setInput(q)}
                    className="px-3 py-2 bg-white border border-slate-200 rounded-full text-sm text-slate-600 hover:border-sky-400 hover:text-sky-600 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </motion.div>
          )}
        </div>
      </ScrollArea>

      {/* Disclaimer */}
      <div className="bg-amber-50 border-t border-amber-100 px-6 py-2">
        <div className="max-w-lg mx-auto flex items-center gap-2 text-xs text-amber-700">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>AI guidance is for general care only. For serious issues, consult an expert.</span>
        </div>
      </div>

      {/* Input Area */}
      <div className="sticky bottom-0 bg-white/90 backdrop-blur-lg border-t border-slate-100 p-4">
        <div className="max-w-lg mx-auto flex gap-3">
          <Input
            ref={inputRef}
            data-testid="chat-input"
            type="text"
            placeholder="Ask about fish care..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={isLoading}
            className="flex-1 h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
          />
          <Button
            data-testid="send-message-btn"
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className="h-12 w-12 bg-sky-600 hover:bg-sky-700 text-white rounded-xl shadow-lg shadow-sky-600/30 hover:scale-105 active:scale-95 transition-all duration-200 disabled:opacity-50 disabled:hover:scale-100"
          >
            <Send className="w-5 h-5" />
          </Button>
        </div>
      </div>
    </div>
  );
};

export default AskAIPage;
