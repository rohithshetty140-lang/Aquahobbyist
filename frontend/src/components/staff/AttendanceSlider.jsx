import { useRef, useState } from 'react';
import { ArrowRight, ArrowLeft, Loader2 } from 'lucide-react';
export const AttendanceSlider = ({ checkedIn, busy, onConfirm }) => {
  const track = useRef(null); const drag = useRef(null); const [position, setPosition] = useState(null);
  const start = checkedIn ? 100 : 0; const value = position ?? start;
  const confirm = () => { const complete = checkedIn ? value <= 12 : value >= 88; setPosition(null); if (complete && !busy) onConfirm(); };
  const pointerDown = e => { if (busy) return; e.currentTarget.setPointerCapture(e.pointerId); drag.current = { x: e.clientX, start }; setPosition(start); };
  const pointerMove = e => { if (!drag.current) return; const travel = Math.max(1, track.current.clientWidth - 64); const delta = (e.clientX - drag.current.x) * 100 / travel; setPosition(Math.max(0, Math.min(100, drag.current.start + delta))); };
  const pointerUp = () => { if (!drag.current) return; drag.current = null; confirm(); };
  return <div ref={track} className={`relative h-16 rounded-lg border ${checkedIn ? 'bg-red-50 border-red-300 text-red-900' : 'bg-emerald-50 border-emerald-300 text-emerald-900'}`} data-testid="attendance-slider">
    <span className="absolute inset-0 flex items-center justify-center text-sm font-semibold pointer-events-none" data-testid="attendance-slider-label">{checkedIn ? '← Slide to check out' : 'Slide to check in →'}</span>
    <button type="button" role="slider" aria-label={checkedIn ? 'Slide left to check out' : 'Slide right to check in'} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value)} aria-orientation="horizontal" disabled={busy} data-testid="attendance-slider-handle"
      onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={pointerUp} onPointerCancel={() => { drag.current = null; setPosition(null); }}
      onKeyDown={e => { if (['ArrowRight', 'ArrowLeft', 'Enter', ' '].includes(e.key)) e.preventDefault(); if (e.key === 'ArrowRight') setPosition(Math.min(100, value + 10)); if (e.key === 'ArrowLeft') setPosition(Math.max(0, value - 10)); if (e.key === 'Enter') confirm(); }}
      className={`absolute top-1 bottom-1 w-14 rounded-md text-white grid place-items-center shadow-sm touch-none ${checkedIn ? 'bg-red-700' : 'bg-emerald-700'} focus-visible:ring-4 focus-visible:ring-sky-300`}
      style={{ left: `calc(4px + (100% - 64px) * ${value / 100})` }}>
      {busy ? <Loader2 size={24} className="animate-spin" /> : checkedIn ? <ArrowLeft size={26} /> : <ArrowRight size={26} />}
    </button>
  </div>;
};