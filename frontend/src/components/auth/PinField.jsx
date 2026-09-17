import { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
export const PinField = ({ id, label, value, onChange, autoComplete = 'new-password' }) => {
  const [visible, setVisible] = useState(false);
  return <label className="auth-field" htmlFor={id}><span>{label}</span><div className="auth-pin-wrap"><input id={id} data-testid={id} type={visible ? 'text' : 'password'} inputMode="numeric" pattern="[0-9]{4}" maxLength={4} minLength={4} autoComplete={autoComplete} value={value} required onChange={e => onChange(e.target.value.replace(/\D/g, '').slice(0, 4))} placeholder="••••" /><button type="button" data-testid={`${id}-visibility`} aria-label={visible ? 'Hide PIN' : 'Show PIN'} title={visible ? 'Hide PIN' : 'Show PIN'} onClick={() => setVisible(v => !v)}>{visible ? <EyeOff size={19} /> : <Eye size={19} />}</button></div></label>;
};