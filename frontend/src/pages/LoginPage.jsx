import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { Droplets, ArrowRight } from 'lucide-react';
import { motion } from 'framer-motion';

const LoginPage = () => {
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [city, setCity] = useState('Thane');
  const [isLoading, setIsLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!name.trim() || !phone.trim()) {
      toast.error('Please enter your name and phone number');
      return;
    }
    
    if (!/^\d{10}$/.test(phone)) {
      toast.error('Please enter a valid 10-digit phone number');
      return;
    }

    setIsLoading(true);
    const result = await login(name.trim(), phone.trim(), city.trim());
    setIsLoading(false);

    if (result.success) {
      toast.success(`Welcome, ${result.user.name}!`);
      navigate('/');
    } else {
      toast.error(result.error);
    }
  };

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Background Image */}
      <div 
        className="absolute inset-0 bg-cover bg-center bg-no-repeat"
        style={{
          backgroundImage: `url('https://images.unsplash.com/photo-1544551763-46a013bb70d5?q=80&w=2070&auto=format&fit=crop')`,
        }}
      >
        {/* Gradient Overlay */}
        <div className="absolute inset-0 bg-gradient-to-b from-sky-100/90 via-sky-50/80 to-white/95" />
      </div>

      {/* Content */}
      <div className="relative z-10 min-h-screen flex flex-col items-center justify-center p-6">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="w-full max-w-md"
        >
          {/* Logo */}
          <div className="text-center mb-8">
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className="inline-flex items-center justify-center w-20 h-20 bg-sky-600 rounded-2xl shadow-2xl shadow-sky-600/40 mb-5"
            >
              <Droplets className="w-10 h-10 text-white" />
            </motion.div>
            <motion.h1
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
              className="font-heading text-4xl font-bold text-slate-900 tracking-tight"
            >
              Aquaworld Nature Gallery
            </motion.h1>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.4 }}
              className="text-slate-600 mt-2 text-lg"
            >
              Professional Aquarium Services in Thane
            </motion.p>
          </div>

          {/* Login Card */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.4 }}
            className="bg-white/95 backdrop-blur-xl border border-white/50 rounded-3xl p-8 shadow-2xl shadow-slate-900/10"
          >
            <h2 className="font-heading text-2xl font-semibold text-slate-900 mb-6">
              Welcome
            </h2>
            
            <form onSubmit={handleSubmit} className="space-y-5">
              <div className="space-y-2">
                <Label htmlFor="name" className="text-slate-700 font-medium">Your Name</Label>
                <Input
                  id="name"
                  data-testid="login-name-input"
                  type="text"
                  placeholder="Enter your name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="h-14 bg-slate-50/80 border-slate-200 focus:ring-2 focus:ring-sky-200 focus:border-sky-500 rounded-xl text-lg px-4"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="phone" className="text-slate-700 font-medium">Phone Number</Label>
                <Input
                  id="phone"
                  data-testid="login-phone-input"
                  type="tel"
                  placeholder="10-digit phone number"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value.replace(/\D/g, '').slice(0, 10))}
                  className="h-14 bg-slate-50/80 border-slate-200 focus:ring-2 focus:ring-sky-200 focus:border-sky-500 rounded-xl text-lg px-4"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="city" className="text-slate-700 font-medium">City</Label>
                <Input
                  id="city"
                  data-testid="login-city-input"
                  type="text"
                  placeholder="Your city"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="h-14 bg-slate-50/80 border-slate-200 focus:ring-2 focus:ring-sky-200 focus:border-sky-500 rounded-xl text-lg px-4"
                />
              </div>

              <Button
                type="submit"
                data-testid="login-submit-btn"
                disabled={isLoading}
                className="w-full h-14 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-semibold text-lg shadow-xl shadow-sky-600/30 hover:shadow-sky-600/40 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 mt-2"
              >
                {isLoading ? (
                  <span className="animate-pulse">Signing in...</span>
                ) : (
                  <>
                    Get Started
                    <ArrowRight className="w-5 h-5 ml-2" />
                  </>
                )}
              </Button>
            </form>
          </motion.div>

          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.6 }}
            className="text-center text-slate-500 text-sm mt-6"
          >
            By continuing, you agree to our terms of service
          </motion.p>
        </motion.div>
      </div>
    </div>
  );
};

export default LoginPage;
