import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { Droplets, Phone, Lock, KeyRound, User, MapPin, RefreshCw } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const PIN_LENGTH = 4;

const LoginPage = () => {
  // Phone state
  const [phone, setPhone] = useState('');
  const [phoneChecked, setPhoneChecked] = useState(false);
  const [isCheckingPhone, setIsCheckingPhone] = useState(false);
  
  // User state
  const [isExistingUser, setIsExistingUser] = useState(false);
  const [hasPin, setHasPin] = useState(false);
  
  // Form fields
  const [name, setName] = useState('');
  const [city, setCity] = useState('Thane');
  const [pin, setPin] = useState(['', '', '', '']);
  const [confirmPin, setConfirmPin] = useState(['', '', '', '']);
  
  // UI state
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [showResetPin, setShowResetPin] = useState(false);
  
  const { login } = useAuth();
  const navigate = useNavigate();
  
  // PIN input refs
  const pinRefs = [useRef(), useRef(), useRef(), useRef()];
  const confirmPinRefs = [useRef(), useRef(), useRef(), useRef()];

  // Clear error when inputs change
  useEffect(() => {
    setError('');
  }, [phone, pin, confirmPin, name]);

  // Check phone number when it's valid 10 digits
  const handlePhoneChange = (value) => {
    const cleaned = value.replace(/\D/g, '').slice(0, 10);
    setPhone(cleaned);
    
    // Reset state if phone changes
    if (phoneChecked) {
      setPhoneChecked(false);
      setIsExistingUser(false);
      setHasPin(false);
      setPin(['', '', '', '']);
      setConfirmPin(['', '', '', '']);
      setShowResetPin(false);
    }
  };

  const checkPhone = async () => {
    if (phone.length !== 10) {
      setError('Please enter a valid 10-digit phone number');
      return;
    }

    setIsCheckingPhone(true);
    setError('');
    
    try {
      const response = await axios.get(`${API}/api/auth/check-phone/${phone}`);
      const { registered, has_pin } = response.data;
      
      setIsExistingUser(registered);
      setHasPin(has_pin);
      setPhoneChecked(true);
      
      // Focus on appropriate field
      setTimeout(() => {
        if (registered && has_pin) {
          pinRefs[0].current?.focus();
        } else if (!registered) {
          // New user - focus on name field
          document.getElementById('name-input')?.focus();
        } else {
          // Existing user without PIN - focus on PIN
          pinRefs[0].current?.focus();
        }
      }, 100);
    } catch (err) {
      console.error('Phone check error:', err);
      // Assume new user if endpoint fails
      setIsExistingUser(false);
      setHasPin(false);
      setPhoneChecked(true);
    } finally {
      setIsCheckingPhone(false);
    }
  };

  // PIN input handlers - using onInput for immediate response
  const handlePinInput = (index, e, isConfirm = false) => {
    const refs = isConfirm ? confirmPinRefs : pinRefs;
    const setter = isConfirm ? setConfirmPin : setPin;
    const currentPin = isConfirm ? [...confirmPin] : [...pin];
    
    // Get the input value and extract only the last digit typed
    const inputValue = e.target.value;
    const digit = inputValue.replace(/\D/g, '').slice(-1);
    
    // Update the current box with the digit (or empty if cleared)
    currentPin[index] = digit;
    setter(currentPin);
    
    // Auto-focus next input immediately after entering a digit
    if (digit && index < PIN_LENGTH - 1) {
      // Use setTimeout to ensure state update completes before focus
      setTimeout(() => {
        refs[index + 1].current?.focus();
        refs[index + 1].current?.select();
      }, 0);
    }
  };

  const handlePinKeyDown = (index, e, isConfirm = false) => {
    const refs = isConfirm ? confirmPinRefs : pinRefs;
    const setter = isConfirm ? setConfirmPin : setPin;
    const currentPin = isConfirm ? [...confirmPin] : [...pin];
    
    if (e.key === 'Backspace') {
      e.preventDefault();
      if (currentPin[index]) {
        // Clear current box and stay focused on it
        currentPin[index] = '';
        setter([...currentPin]);
        // Re-focus to maintain position after state update
        setTimeout(() => {
          refs[index].current?.focus();
        }, 0);
      } else if (index > 0) {
        // Move to previous box and clear it
        currentPin[index - 1] = '';
        setter([...currentPin]);
        setTimeout(() => {
          refs[index - 1].current?.focus();
        }, 0);
      }
    } else if (e.key >= '0' && e.key <= '9') {
      // Handle digit keys directly for more reliable input
      e.preventDefault();
      currentPin[index] = e.key;
      setter([...currentPin]);
      
      if (index < PIN_LENGTH - 1) {
        setTimeout(() => {
          refs[index + 1].current?.focus();
          refs[index + 1].current?.select();
        }, 0);
      }
    } else if (e.key === 'ArrowLeft' && index > 0) {
      e.preventDefault();
      refs[index - 1].current?.focus();
    } else if (e.key === 'ArrowRight' && index < PIN_LENGTH - 1) {
      e.preventDefault();
      refs[index + 1].current?.focus();
    }
  };

  const handlePinPaste = (e, isConfirm = false) => {
    e.preventDefault();
    const refs = isConfirm ? confirmPinRefs : pinRefs;
    const setter = isConfirm ? setConfirmPin : setPin;
    const pastedData = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, PIN_LENGTH);
    const newPin = ['', '', '', ''];
    
    for (let i = 0; i < pastedData.length && i < PIN_LENGTH; i++) {
      newPin[i] = pastedData[i];
    }
    
    setter(newPin);
    
    // Focus on the appropriate box after paste
    const focusIndex = Math.min(pastedData.length, PIN_LENGTH - 1);
    setTimeout(() => {
      refs[focusIndex].current?.focus();
    }, 0);
  };

  // Login with PIN (existing user)
  const handleLogin = async () => {
    const pinValue = pin.join('');
    
    if (pinValue.length !== PIN_LENGTH) {
      setError(`Please enter your ${PIN_LENGTH}-digit PIN`);
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      const response = await axios.post(`${API}/api/auth/login/pin`, {
        phone,
        pin: pinValue
      });

      if (response.data.token) {
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('user', JSON.stringify(response.data.user));
        toast.success(`Welcome back, ${response.data.user.name}!`);
        window.location.href = '/';
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || 'Invalid PIN';
      setError(errorMsg);
      setPin(['', '', '', '']);
      pinRefs[0].current?.focus();
    } finally {
      setIsLoading(false);
    }
  };

  // Register new user or set PIN for existing user
  const handleRegister = async () => {
    const pinValue = pin.join('');
    const confirmValue = confirmPin.join('');
    
    // Validation
    if (!isExistingUser && !name.trim()) {
      setError('Please enter your name');
      return;
    }
    
    if (pinValue.length !== PIN_LENGTH) {
      setError(`Please enter a ${PIN_LENGTH}-digit PIN`);
      return;
    }
    
    if (pinValue !== confirmValue) {
      setError('PINs do not match');
      setConfirmPin(['', '', '', '']);
      confirmPinRefs[0].current?.focus();
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      const response = await axios.post(`${API}/api/auth/register`, {
        phone,
        name: name.trim() || 'User',
        pin: pinValue,
        city: city.trim()
      });

      if (response.data.success && response.data.token) {
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('user', JSON.stringify(response.data.user));
        toast.success(`Welcome, ${response.data.user.name}!`);
        window.location.href = '/';
      }
    } catch (err) {
      // Fallback to legacy login for existing users
      if (isExistingUser) {
        try {
          const legacyResult = await login(name.trim() || 'User', phone, city.trim());
          if (legacyResult.success) {
            toast.success(`Welcome, ${legacyResult.user.name}!`);
            navigate('/');
            return;
          }
        } catch (e) {
          // Continue to show error
        }
      }
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setIsLoading(false);
    }
  };

  // Reset PIN
  const handleResetPin = async () => {
    const pinValue = pin.join('');
    const confirmValue = confirmPin.join('');
    
    if (pinValue.length !== PIN_LENGTH) {
      setError(`Please enter a ${PIN_LENGTH}-digit PIN`);
      return;
    }
    
    if (pinValue !== confirmValue) {
      setError('PINs do not match');
      setConfirmPin(['', '', '', '']);
      confirmPinRefs[0].current?.focus();
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      await axios.post(`${API}/api/auth/reset-pin`, {
        phone,
        new_pin: pinValue
      });

      toast.success('PIN reset successful! Please login.');
      setShowResetPin(false);
      setPin(['', '', '', '']);
      setConfirmPin(['', '', '', '']);
      setTimeout(() => pinRefs[0].current?.focus(), 100);
    } catch (err) {
      setError(err.response?.data?.detail || 'PIN reset failed');
    } finally {
      setIsLoading(false);
    }
  };

  // PIN Input Component
  const PinInput = ({ pinState, refs, isConfirm = false, label }) => (
    <div className="space-y-2">
      <Label className="text-slate-700 font-medium">{label}</Label>
      <div className="flex justify-center gap-3">
        {pinState.map((digit, index) => (
          <input
            key={index}
            ref={refs[index]}
            type="text"
            inputMode="numeric"
            pattern="[0-9]*"
            maxLength={1}
            value={digit}
            onInput={(e) => handlePinInput(index, e, isConfirm)}
            onKeyDown={(e) => handlePinKeyDown(index, e, isConfirm)}
            onPaste={(e) => handlePinPaste(e, isConfirm)}
            onFocus={(e) => e.target.select()}
            autoComplete="off"
            className="w-14 h-14 text-center text-2xl font-bold bg-slate-50/80 border-2 border-slate-200 focus:border-sky-500 focus:ring-2 focus:ring-sky-200 rounded-xl outline-none transition-all"
            style={{ caretColor: 'transparent' }}
            data-testid={`pin-input-${isConfirm ? 'confirm-' : ''}${index}`}
          />
        ))}
      </div>
    </div>
  );

  // Determine what to show
  const showLoginForm = phoneChecked && isExistingUser && hasPin && !showResetPin;
  const showRegisterForm = phoneChecked && (!isExistingUser || (isExistingUser && !hasPin));
  const showResetForm = phoneChecked && showResetPin;

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Background */}
      <div 
        className="absolute inset-0 bg-cover bg-center bg-no-repeat"
        style={{
          backgroundImage: `url('https://images.unsplash.com/photo-1544551763-46a013bb70d5?q=80&w=2070&auto=format&fit=crop')`,
        }}
      >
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
          {/* Logo & Branding */}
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
              Matsya
            </motion.h1>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.4 }}
              className="text-slate-600 mt-2 text-base leading-relaxed"
            >
              India's Home for Aquarium Lovers
              <br />
              <span className="text-sm text-slate-500">Aapke Paas Ki Dukaan Se</span>
            </motion.p>
          </div>

          {/* Single Login Card */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.4 }}
            className="bg-white/95 backdrop-blur-xl border border-white/50 rounded-3xl p-8 shadow-2xl shadow-slate-900/10"
          >
            {/* Phone Input - Always Visible */}
            <div className="space-y-4">
              <div className="flex items-center gap-2 mb-4">
                <Phone className="w-5 h-5 text-sky-600" />
                <h2 className="font-heading text-xl font-semibold text-slate-900">
                  {!phoneChecked ? 'Welcome' : (showLoginForm ? 'Welcome Back' : (showResetForm ? 'Reset PIN' : 'Create Account'))}
                </h2>
              </div>

              {/* Phone Number Field */}
              <div className="space-y-2">
                <Label htmlFor="phone" className="text-slate-700 font-medium flex items-center gap-2">
                  <Phone className="w-4 h-4" />
                  Phone Number
                </Label>
                <div className="flex gap-2">
                  <Input
                    id="phone"
                    data-testid="login-phone-input"
                    type="tel"
                    placeholder="Enter 10-digit mobile number"
                    value={phone}
                    onChange={(e) => handlePhoneChange(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && phone.length === 10 && !phoneChecked) {
                        checkPhone();
                      }
                    }}
                    className="h-12 bg-slate-50/80 border-slate-200 focus:ring-2 focus:ring-sky-200 focus:border-sky-500 rounded-xl text-lg px-4 flex-1"
                    disabled={phoneChecked}
                    autoFocus
                  />
                  {!phoneChecked && (
                    <Button
                      type="button"
                      onClick={checkPhone}
                      disabled={isCheckingPhone || phone.length !== 10}
                      className="h-12 px-4 bg-sky-600 hover:bg-sky-700 text-white rounded-xl"
                      data-testid="phone-check-btn"
                    >
                      {isCheckingPhone ? '...' : 'Next'}
                    </Button>
                  )}
                  {phoneChecked && (
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => {
                        setPhoneChecked(false);
                        setPhone('');
                        setPin(['', '', '', '']);
                        setConfirmPin(['', '', '', '']);
                        setShowResetPin(false);
                        setError('');
                      }}
                      className="h-12 px-4 rounded-xl"
                      data-testid="change-phone-btn"
                    >
                      Change
                    </Button>
                  )}
                </div>
              </div>

              {/* Existing User - PIN Login */}
              {showLoginForm && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  transition={{ duration: 0.3 }}
                  className="space-y-4 pt-4 border-t border-slate-100"
                >
                  <p className="text-sm text-slate-500 text-center">Enter your 4-digit PIN</p>
                  
                  <PinInput pinState={pin} refs={pinRefs} label="PIN" />

                  <Button
                    type="button"
                    onClick={handleLogin}
                    disabled={isLoading || pin.join('').length !== PIN_LENGTH}
                    className="w-full h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-semibold shadow-lg shadow-sky-600/30 transition-all"
                    data-testid="login-btn"
                  >
                    {isLoading ? 'Logging in...' : 'Login'}
                  </Button>

                  <button
                    type="button"
                    onClick={() => {
                      setShowResetPin(true);
                      setPin(['', '', '', '']);
                      setConfirmPin(['', '', '', '']);
                    }}
                    className="w-full text-center text-sky-600 hover:text-sky-700 text-sm font-medium flex items-center justify-center gap-1"
                    data-testid="forgot-pin-btn"
                  >
                    <RefreshCw className="w-4 h-4" />
                    Forgot PIN? Reset it
                  </button>
                </motion.div>
              )}

              {/* New User - Registration Form */}
              {showRegisterForm && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  transition={{ duration: 0.3 }}
                  className="space-y-4 pt-4 border-t border-slate-100"
                >
                  <p className="text-sm text-slate-500 text-center">
                    {isExistingUser ? 'Set up your PIN to continue' : 'Enter your details to get started'}
                  </p>

                  {/* Name & City - Only for new users */}
                  {!isExistingUser && (
                    <>
                      <div className="space-y-2">
                        <Label className="text-slate-700 font-medium flex items-center gap-2">
                          <User className="w-4 h-4" />
                          Your Name
                        </Label>
                        <Input
                          id="name-input"
                          data-testid="register-name-input"
                          type="text"
                          placeholder="Enter your name"
                          value={name}
                          onChange={(e) => setName(e.target.value)}
                          className="h-12 bg-slate-50/80 border-slate-200 rounded-xl"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label className="text-slate-700 font-medium flex items-center gap-2">
                          <MapPin className="w-4 h-4" />
                          City
                        </Label>
                        <Input
                          data-testid="register-city-input"
                          type="text"
                          placeholder="Your city"
                          value={city}
                          onChange={(e) => setCity(e.target.value)}
                          className="h-12 bg-slate-50/80 border-slate-200 rounded-xl"
                        />
                      </div>
                    </>
                  )}

                  <PinInput pinState={pin} refs={pinRefs} label="Create 4-Digit PIN" />
                  <PinInput pinState={confirmPin} refs={confirmPinRefs} isConfirm label="Confirm PIN" />

                  <Button
                    type="button"
                    onClick={handleRegister}
                    disabled={isLoading}
                    className="w-full h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-semibold shadow-lg shadow-sky-600/30 transition-all"
                    data-testid="register-btn"
                  >
                    {isLoading ? 'Creating...' : (isExistingUser ? 'Set PIN & Login' : 'Register')}
                  </Button>
                </motion.div>
              )}

              {/* Reset PIN Form */}
              {showResetForm && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  transition={{ duration: 0.3 }}
                  className="space-y-4 pt-4 border-t border-slate-100"
                >
                  <p className="text-sm text-slate-500 text-center">Create a new 4-digit PIN</p>

                  <PinInput pinState={pin} refs={pinRefs} label="New PIN" />
                  <PinInput pinState={confirmPin} refs={confirmPinRefs} isConfirm label="Confirm New PIN" />

                  <Button
                    type="button"
                    onClick={handleResetPin}
                    disabled={isLoading}
                    className="w-full h-12 bg-sky-600 hover:bg-sky-700 text-white rounded-full font-semibold shadow-lg shadow-sky-600/30 transition-all"
                    data-testid="reset-pin-btn"
                  >
                    {isLoading ? 'Resetting...' : 'Reset PIN'}
                  </Button>

                  <button
                    type="button"
                    onClick={() => {
                      setShowResetPin(false);
                      setPin(['', '', '', '']);
                      setConfirmPin(['', '', '', '']);
                    }}
                    className="w-full text-center text-slate-500 hover:text-slate-700 text-sm"
                  >
                    Back to Login
                  </button>
                </motion.div>
              )}

              {/* Error Message */}
              {error && (
                <motion.p
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-red-500 text-sm text-center bg-red-50 p-3 rounded-xl"
                >
                  {error}
                </motion.p>
              )}
            </div>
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
