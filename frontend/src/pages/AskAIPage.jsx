import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import { toast } from 'sonner';
import { ArrowLeft, Send, Sparkles, AlertCircle, HelpCircle, ChevronDown, ChevronUp, Crown } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AskAIPage = () => {
  const { getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showFaq, setShowFaq] = useState(true);
  const [faqList, setFaqList] = useState([]);
  const [faqLoaded, setFaqLoaded] = useState(false);
  const [usage, setUsage] = useState({ used: 0, limit: 3, remaining: 3 });
  const [limitReached, setLimitReached] = useState(false);
  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    fetchUsage();
    fetchFaq();
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const fetchUsage = async () => {
    try {
      const response = await axios.get(`${API}/chat/usage`, {
        headers: getAuthHeaders()
      });
      setUsage(response.data);
      setLimitReached(response.data.remaining <= 0);
    } catch (error) {
      console.error('Error fetching usage:', error);
    }
  };

  const fetchFaq = async () => {
    try {
      const response = await axios.get(`${API}/chat/faq`);
      setFaqList(response.data);
      setFaqLoaded(true);
    } catch (error) {
      console.error('Error fetching FAQ:', error);
      setFaqLoaded(true);
    }
  };

  const handleFaqClick = (faq) => {
    // Add FAQ as a message pair without using AI credits
    setMessages(prev => [
      ...prev,
      { id: `user-${Date.now()}`, type: 'user', text: faq.question },
      { id: `ai-${Date.now()}`, type: 'ai', text: faq.answer }
    ]);
    setShowFaq(false);
  };

  const handleSend = async () => {
    const message = input.trim();
    if (!message || isLoading) return;

    if (limitReached) {
      toast.error('Daily limit reached. Try again tomorrow!');
      return;
    }

    const userMessage = {
      id: `user-${Date.now()}`,
      type: 'user',
      text: message
    };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);
    setShowFaq(false);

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
      
      // Refresh usage count
      fetchUsage();
    } catch (error) {
      console.error('Chat error:', error);
      if (error.response?.status === 429) {
        setLimitReached(true);
        const errorMessage = {
          id: `limit-${Date.now()}`,
          type: 'system',
          text: "You've used all 3 free questions today. Premium coming soon for unlimited access!"
        };
        setMessages(prev => [...prev, errorMessage]);
      } else {
        toast.error('Unable to get response. Please try again.');
        const errorMessage = {
          id: `error-${Date.now()}`,
          type: 'ai',
          text: "I'm sorry, I couldn't process your request. Please try again."
        };
        setMessages(prev => [...prev, errorMessage]);
      }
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
          {/* Usage Counter */}
          <div className="text-right">
            <p className="text-xs text-slate-500">Questions today</p>
            <p className={`text-sm font-semibold ${usage.remaining > 0 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {usage.remaining}/{usage.limit} left
            </p>
          </div>
        </div>
      </header>

      {/* Chat Area */}
      <ScrollArea className="flex-1 p-6" ref={scrollRef}>
        <div className="max-w-lg mx-auto space-y-4">
          {/* FAQ Section */}
          {messages.length === 0 && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              {/* Welcome */}
              <div className="bg-white/80 backdrop-blur-md border border-white/20 rounded-2xl p-4 shadow-sm">
                <p className="text-slate-700">
                  Hello! I'm here to help with your aquarium questions. Check the FAQs below or ask me anything about fish care.
                </p>
              </div>

              {/* FAQ Toggle */}
              <button
                data-testid="toggle-faq-btn"
                onClick={() => setShowFaq(!showFaq)}
                className="w-full flex items-center justify-between bg-sky-50 rounded-xl p-4 border border-sky-200"
              >
                <div className="flex items-center gap-2">
                  <HelpCircle className="w-5 h-5 text-sky-600" />
                  <span className="font-medium text-sky-700">Frequently Asked Questions</span>
                </div>
                {showFaq ? <ChevronUp className="w-5 h-5 text-sky-600" /> : <ChevronDown className="w-5 h-5 text-sky-600" />}
              </button>

              {/* FAQ List */}
              <AnimatePresence>
                {showFaq && faqList.length > 0 && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="space-y-2"
                  >
                    {faqList.map((faq, index) => (
                      <button
                        key={index}
                        data-testid={`faq-${index}-btn`}
                        onClick={() => handleFaqClick(faq)}
                        className="w-full text-left p-3 bg-white rounded-xl border border-slate-200 hover:border-sky-400 hover:bg-sky-50 transition-colors"
                      >
                        <p className="text-sm font-medium text-slate-800">{faq.question}</p>
                      </button>
                    ))}
                    <p className="text-xs text-slate-500 text-center pt-2">
                      Tap a question for instant answers (doesn't use your daily limit)
                    </p>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          )}

          {/* Messages */}
          <AnimatePresence>
            {messages.map((msg, index) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: index === messages.length - 1 ? 0.1 : 0 }}
                className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.type === 'system' ? (
                  <div className="w-full bg-amber-50 border border-amber-200 rounded-2xl p-4 text-center">
                    <Crown className="w-6 h-6 text-amber-500 mx-auto mb-2" />
                    <p className="text-sm text-amber-800">{msg.text}</p>
                  </div>
                ) : (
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
                )}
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
        </div>
      </ScrollArea>

      {/* Limit Warning */}
      {limitReached && (
        <div className="bg-amber-50 border-t border-amber-100 px-6 py-3">
          <div className="max-w-lg mx-auto flex items-center gap-2 text-sm text-amber-700">
            <Crown className="w-5 h-5 flex-shrink-0" />
            <span>Daily limit reached. Need unlimited AI help? Premium coming soon!</span>
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div className="bg-slate-50 border-t border-slate-100 px-6 py-2">
        <div className="max-w-lg mx-auto flex items-center gap-2 text-xs text-slate-500">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>AI guidance is for general care only. For serious issues, book a service.</span>
        </div>
      </div>

      {/* Input Area */}
      <div className="sticky bottom-0 bg-white/90 backdrop-blur-lg border-t border-slate-100 p-4">
        <div className="max-w-lg mx-auto flex gap-3">
          <Input
            ref={inputRef}
            data-testid="chat-input"
            type="text"
            placeholder={limitReached ? "Daily limit reached..." : "Ask about fish care..."}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={isLoading || limitReached}
            className="flex-1 h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl disabled:opacity-50"
          />
          <Button
            data-testid="send-message-btn"
            onClick={handleSend}
            disabled={!input.trim() || isLoading || limitReached}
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
