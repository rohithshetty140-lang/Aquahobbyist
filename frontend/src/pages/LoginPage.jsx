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
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-sky-50 flex flex-col">
      {/* Decorative blobs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-sky-100 rounded-full blur-3xl opacity-60" />
        <div className="absolute top-1/2 -left-40 w-96 h-96 bg-blue-100 rounded-full blur-3xl opacity-40" />
      </div>

      <div className="flex-1 flex flex-col items-center justify-center p-6 relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="w-full max-w-md"
        >
          {/* Logo */}
          <div className="text-center mb-10">
            <motion.div
              initial={{ scale: 0.8 }}
              animate={{ scale: 1 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className="inline-flex items-center justify-center w-16 h-16 bg-sky-600 rounded-2xl shadow-lg shadow-sky-600/30 mb-4"
            >
              <Droplets className="w-8 h-8 text-white" />
            </motion.div>
            <h1 className="font-heading text-3xl font-bold text-slate-900 tracking-tight">
              AquaHobbyist
            </h1>
            <p className="text-slate-500 mt-2">Professional Aquarium Services in Thane</p>
          </div>

          {/* Login Form */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
            className="bg-white/80 backdrop-blur-md border border-white/20 rounded-3xl p-8 shadow-xl"
          >
            <h2 className="font-heading text-xl font-semibold text-slate-900 mb-6">
              Welcome
            </h2>
            
            <form onSubmit={handleSubmit} className="space-y-5">
              <div className="space-y-2">
                <Label htmlFor="name" className="text-slate-700">Your Name</Label>
                <Input
                  id="name"
                  data-testid="login-name-input"
                  type="text"
                  placeholder="Enter your name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="phone" className="text-slate-700">Phone Number</Label>
                <Input
                  id="phone"
                  data-testid="login-phone-input"
                  type="tel"
                  placeholder="10-digit phone number"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value.replace(/\D/g, '').slice(0, 10))}
                  className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="city" className="text-slate-700">City</Label>
                <Input
                  id="city"
                  data-testid="login-city-input"
                  type="text"
                  placeholder="Your city"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="h-12 bg-slate-50 border-slate-200 focus:ring-2 focus:ring-sky-100 focus:border-sky-400 rounded-xl"
                />
              </div>

              <Button
                type="submit"
                data-testid="login-submit-btn"
                disabled={isLoading}
                className="w-full h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-medium shadow-lg shadow-sky-600/30 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200"
              >
                {isLoading ? (
                  <span className="animate-pulse">Signing in...</span>
                ) : (
                  <>
                    Get Started
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </>
                )}
              </Button>
            </form>
          </motion.div>

          <p className="text-center text-slate-400 text-sm mt-6">
            By continuing, you agree to our terms of service
          </p>
        </motion.div>
      </div>
    </div>
  );
};

export default LoginPage;
