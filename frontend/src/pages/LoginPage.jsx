import { useState } from 'react';
import axios from 'axios';
import { ArrowRight, ArrowLeft, Fish, Pencil, ShieldCheck } from 'lucide-react';
import { PinField } from '@/components/auth/PinField';
import { RecoveryFields } from '@/components/auth/RecoveryFields';
import { apiError } from '@/lib/apiError';
import './login.css';
const API = `${process.env.REACT_APP_BACKEND_URL}/api/auth`;
const BRAND = 'Aquaworld Nature Gallery';

export default function LoginPage() {
  const [mode, setMode] = useState('phone');
  const [phone, setPhone] = useState(''); const [name, setName] = useState('');
  const [pin, setPin] = useState(''); const [confirm, setConfirm] = useState('');
  const [question, setQuestion] = useState('colour'); const [answer, setAnswer] = useState('');
  const [savedQuestion, setSavedQuestion] = useState(null);
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [notice, setNotice] = useState('');
  const complete = data => { localStorage.setItem('token', data.token); localStorage.removeItem('user'); window.location.assign('/'); };
  const reset = () => { setMode('phone'); setPin(''); setConfirm(''); setQuestion('colour'); setAnswer(''); setName(''); setPending(null); setSavedQuestion(null); setError(''); setNotice(''); };
  const submit = async e => {
    e.preventDefault(); if (busy) return; setError(''); setNotice('');
    if (['register', 'recover'].includes(mode) && pin !== confirm) { setError('Your PINs do not match.'); return; }
    setBusy(true);
    try {
      if (mode === 'phone') {
        const { data } = await axios.get(`${API}/check-phone/${phone}`);
        if (data.registered && !data.has_pin) { setError('This account needs assisted PIN setup. Please contact your shop.'); return; }
        setSavedQuestion(data.recovery_question || null);
        if (data.recovery_question) setQuestion(data.recovery_question);
        setMode(data.registered ? 'login' : 'register');
      } else if (mode === 'register') { setMode('questions'); }
      else if (mode === 'questions') {
        const { data } = await axios.post(`${API}/register`, { phone, name: name.trim(), pin, recovery_question: question, recovery_answer: answer }); complete(data);
      } else if (mode === 'login') {
        const { data } = await axios.post(`${API}/login/pin`, { phone, pin });
        if (!data.user.recovery_configured) { setPending(data); setName(data.user.name || ''); setMode('setup'); }
        else complete(data);
      } else if (mode === 'setup') {
        const { data } = await axios.post(`${API}/recovery/setup`, { name: name.trim(), current_pin: pin, recovery_question: question, recovery_answer: answer }, { headers: { Authorization: `Bearer ${pending.token}` } }); complete(data);
      } else if (mode === 'recover') {
        await axios.post(`${API}/reset-pin`, { phone, new_pin: pin, recovery_question: question, recovery_answer: answer });
        setPin(''); setConfirm(''); setAnswer(''); setMode('login'); setNotice('PIN reset. Sign in with your new PIN.');
      }
    } catch (e) { setError(apiError(e, 'Unable to continue. Please try again.')); }
    finally { setBusy(false); }
  };
  const titles = { phone: `Welcome to ${BRAND}`, login: 'Welcome back', register: 'Make yourself at home', questions: 'Your recovery question', recover: 'Reset your PIN', setup: 'Make your profile yours' };
  const subtitles = { phone: 'A home for you and your aquarium.', login: 'Your underwater world awaits.', register: 'Let\u2019s start with your name and PIN.', questions: 'Pick one question and keep the answer private.', recover: 'Answer the question you saved with your account.', setup: 'Confirm your name and save your recovery answer.' };
  return <main className="matsya-auth" data-testid="login-page">
    <img className="auth-aquarium" src="/images/matsya-freshwater.jpg" alt="Neon tetras among freshwater plants and driftwood" data-testid="login-aquarium-photo" />
    <div className="auth-shade" />
    <div className="auth-shell">
      <header className="auth-brand"><span className="auth-brand-mark"><Fish size={32} strokeWidth={1.6} />AQUAWORLD</span><h1>Small worlds.<br />Endless wonder.</h1><p>For the love of freshwater.</p><span className="auth-editorial">NATURE GALLERY</span></header>
      <section className="auth-form-section" aria-label="Account access" data-testid="auth-form-section">
        <div className="auth-form-heading"><span className="auth-eyebrow">{['register', 'questions'].includes(mode) ? 'JOIN THE COMMUNITY' : mode === 'recover' ? 'ACCOUNT RECOVERY' : 'YOUR AQUAWORLD ACCOUNT'}</span><h2>{titles[mode]}</h2><p>{subtitles[mode]}</p></div>
        {mode !== 'phone' && <div className="auth-phone-summary"><span data-testid="auth-selected-phone">+91 {phone}</span><button type="button" data-testid="change-phone-btn" onClick={reset} title="Change mobile number" aria-label="Change mobile number"><Pencil size={16} /></button></div>}
        <form onSubmit={submit} className="auth-form">
          {mode === 'phone' && <label className="auth-field" htmlFor="login-phone-input"><span>Mobile number</span><div className="auth-phone-wrap"><span>+91</span><input id="login-phone-input" data-testid="login-phone-input" type="tel" inputMode="numeric" autoComplete="tel-national" value={phone} onChange={e => setPhone(e.target.value.replace(/\D/g, '').slice(0, 10))} placeholder="Your 10-digit number" required minLength={10} maxLength={10} pattern="[0-9]{10}" autoFocus /></div></label>}
          {['register', 'setup'].includes(mode) && <label className="auth-field" htmlFor="register-name-input"><span>Your name</span><input id="register-name-input" data-testid="register-name-input" value={name} onChange={e => setName(e.target.value)} required minLength={2} maxLength={100} autoComplete="name" placeholder="What should we call you?" /></label>}
          {['login', 'register', 'recover'].includes(mode) && <PinField id="login-pin-input" label={mode === 'login' ? 'Your 4-digit PIN' : 'Set a 4-digit PIN'} value={pin} onChange={setPin} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />}
          {['register', 'recover'].includes(mode) && <PinField id="confirm-pin-input" label="Confirm PIN" value={confirm} onChange={setConfirm} />}
          {['questions', 'recover', 'setup'].includes(mode) && <RecoveryFields question={question} setQuestion={setQuestion} answer={answer} setAnswer={setAnswer} lockQuestion={mode === 'recover' && Boolean(savedQuestion)} />}
          {mode === 'recover' && !savedQuestion && <p className="auth-notice">No recovery answer is saved for this number. Ask the Super Admin to reset your PIN.</p>}
          {error && <p className="auth-error" role="alert" data-testid="login-error">{error}</p>}
          {notice && <p className="auth-notice" role="status" data-testid="login-notice">{notice}</p>}
          <button type="submit" className="auth-submit" data-testid={mode === 'phone' ? 'phone-check-btn' : mode === 'login' ? 'login-btn' : mode === 'recover' ? 'reset-pin-submit-btn' : mode === 'questions' ? 'register-btn' : mode === 'setup' ? 'recovery-setup-btn' : 'register-next-btn'} disabled={busy}>{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : mode === 'questions' ? 'Create my account' : mode === 'recover' ? 'Reset PIN' : mode === 'setup' ? 'Save & continue' : 'Continue'}<ArrowRight size={18} /></button>
          {mode === 'login' && <button type="button" className="auth-text-button" data-testid="forgot-pin-btn" onClick={() => { setMode('recover'); setPin(''); setError(''); }}>Forgot PIN?</button>}
          {['recover', 'questions'].includes(mode) && <button type="button" className="auth-text-button" data-testid="auth-back-btn" onClick={() => { setMode(mode === 'recover' ? 'login' : 'register'); setError(''); }}><ArrowLeft size={16} />Back</button>}
        </form>
        <footer className="auth-trust"><ShieldCheck size={16} /><span>Your account. Your aquarium.</span></footer>
      </section>
    </div>
  </main>;
}
