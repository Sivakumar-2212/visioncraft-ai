import React, { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { AlertCircle, Check, Loader2, RotateCcw } from 'lucide-react';

/**
 * Signature Interaction 1: Toggle Squash
 * - Slight squash when pressed
 * - Smooth thumb movement + spring expansion
 */
export function AnimatedToggle({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  id,
}) {
  const prefersReduced = useReducedMotion();
  const [pressed, setPressed] = useState(false);

  return (
    <div className="flex items-center justify-between gap-4">
      {(label || description) && (
        <div className="min-w-0">
          {label && (
            <label
              htmlFor={id}
              className="block text-sm font-medium text-slate-200 cursor-pointer"
            >
              {label}
            </label>
          )}
          {description && (
            <p className="text-xs text-slate-400 mt-0.5">{description}</p>
          )}
        </div>
      )}

      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => !disabled && onChange(!checked)}
        onPointerDown={() => setPressed(true)}
        onPointerUp={() => setPressed(false)}
        onPointerLeave={() => setPressed(false)}
        onKeyDown={(e) => {
          if (e.key === ' ' || e.key === 'Enter') {
            setPressed(true);
          }
        }}
        onKeyUp={() => setPressed(false)}
        className={`relative inline-flex h-7 w-12 shrink-0 cursor-pointer items-center rounded-full p-1 transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${
          checked ? 'bg-indigo-500' : 'bg-slate-700/80'
        } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
      >
        <motion.span
          layout
          transition={
            prefersReduced
              ? { duration: 0.05 }
              : { type: 'spring', stiffness: 520, damping: 28 }
          }
          animate={
            prefersReduced
              ? {}
              : {
                  scaleX: pressed ? 1.24 : 1,
                  scaleY: pressed ? 0.84 : 1,
                  x: checked ? 20 : 0,
                }
          }
          style={{ originX: checked ? 1 : 0 }}
          className="block h-5 w-5 rounded-full bg-white shadow-md"
        />
      </button>
    </div>
  );
}

/**
 * Signature Interaction 2: Hold-to-Confirm
 * - Press & hold for `durationMs` (default 1200ms)
 * - Label switches to "Keep holding..."
 * - Releasing early cancels cleanly
 * - Supports mouse, touch, and keyboard (Space / Enter)
 */
export function HoldToConfirmButton({
  onConfirm,
  label = 'Delete',
  holdingLabel = 'Keep holding...',
  completedLabel = 'Done',
  durationMs = 1200,
  variant = 'danger',
  icon: Icon,
  disabled = false,
  className = '',
}) {
  const prefersReduced = useReducedMotion();
  const [holding, setHolding] = useState(false);
  const [progress, setProgress] = useState(0);
  const [completed, setCompleted] = useState(false);
  const rafRef = useRef(null);
  const startRef = useRef(0);
  const activeRef = useRef(false);

  const stopHold = (resetProgress = true) => {
    activeRef.current = false;
    setHolding(false);
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (resetProgress) {
      setProgress(0);
    }
  };

  const startHold = () => {
    if (disabled || completed || activeRef.current) return;
    activeRef.current = true;
    setHolding(true);
    startRef.current = performance.now();

    const tick = (now) => {
      if (!activeRef.current) return;
      const elapsed = now - startRef.current;
      const pct = Math.min(100, (elapsed / durationMs) * 100);
      setProgress(pct);
      if (pct >= 100) {
        stopHold(false);
        setCompleted(true);
        Promise.resolve(onConfirm?.()).finally(() => {
          setTimeout(() => {
            setCompleted(false);
            setProgress(0);
          }, 900);
        });
      } else {
        rafRef.current = requestAnimationFrame(tick);
      }
    };
    rafRef.current = requestAnimationFrame(tick);
  };

  useEffect(() => {
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, []);

  const palette =
    variant === 'danger'
      ? 'border-rose-500/40 bg-rose-500/10 text-rose-300 hover:bg-rose-500/15'
      : 'border-amber-500/40 bg-amber-500/10 text-amber-200 hover:bg-amber-500/15';

  const fillBg = variant === 'danger' ? 'bg-rose-500/35' : 'bg-amber-500/35';

  return (
    <motion.button
      type="button"
      disabled={disabled}
      onPointerDown={startHold}
      onPointerUp={() => stopHold(true)}
      onPointerLeave={() => stopHold(true)}
      onPointerCancel={() => stopHold(true)}
      onKeyDown={(e) => {
        if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) {
          e.preventDefault();
          startHold();
        }
      }}
      onKeyUp={(e) => {
        if (e.key === ' ' || e.key === 'Enter') {
          e.preventDefault();
          stopHold(true);
        }
      }}
      whileTap={prefersReduced ? {} : { scale: 0.98 }}
      aria-label={`${label} (press and hold to confirm)`}
      className={`relative overflow-hidden select-none inline-flex items-center justify-center gap-2 rounded-lg border px-3.5 py-2 text-xs font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500 ${palette} ${
        disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
      } ${className}`}
    >
      <span
        className={`absolute inset-y-0 left-0 ${fillBg} transition-[width] duration-75`}
        style={{ width: `${progress}%` }}
      />
      <span className="relative z-10 flex items-center gap-1.5">
        {completed ? (
          <>
            <Check className="h-3.5 w-3.5 text-emerald-300" />
            <span>{completedLabel}</span>
          </>
        ) : (
          <>
            {Icon && <Icon className="h-3.5 w-3.5" />}
            <span>{holding ? holdingLabel : label}</span>
          </>
        )}
      </span>
    </motion.button>
  );
}

/**
 * Signature Interaction 3: Tap-Pill Glide
 * - Active background pill glides smoothly using layoutId
 */
export function GlidePillTabs({
  tabs,
  activeTab,
  onChange,
  layoutGroupId = 'glide-tabs',
  size = 'md',
  className = '',
}) {
  const prefersReduced = useReducedMotion();

  return (
    <div
      role="tablist"
      className={`inline-flex items-center rounded-xl border border-slate-800 bg-slate-900/80 p-1 ${className}`}
    >
      {tabs.map((tab) => {
        const active = tab.id === activeTab;
        const Icon = tab.icon;
        return (
          <button
            key={tab.id}
            role="tab"
            type="button"
            aria-selected={active}
            onClick={() => onChange(tab.id)}
            className={`relative flex items-center gap-1.5 rounded-lg font-medium transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 ${
              size === 'sm' ? 'px-2.5 py-1 text-xs' : 'px-3.5 py-1.5 text-xs sm:text-sm'
            } ${active ? 'text-white' : 'text-slate-400 hover:text-slate-200'}`}
          >
            {active && (
              <motion.span
                layoutId={layoutGroupId}
                transition={
                  prefersReduced
                    ? { duration: 0.05 }
                    : { type: 'spring', stiffness: 420, damping: 34 }
                }
                className="absolute inset-0 rounded-lg bg-indigo-500/25 border border-indigo-400/40 shadow-sm"
              />
            )}
            <span className="relative z-10 flex items-center gap-1.5">
              {Icon && <Icon className="h-3.5 w-3.5" />}
              <span>{tab.label}</span>
              {tab.badge !== undefined && (
                <span className="ml-0.5 rounded-full bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                  {tab.badge}
                </span>
              )}
            </span>
          </button>
        );
      })}
    </div>
  );
}

/**
 * Signature Interaction 4: Button-to-Progress Transformation
 * - Idle -> Loading (indeterminate or percentage) -> Success checkmark or Error retry
 */
export function ProgressActionButton({
  status = 'idle', // idle | loading | success | error
  onClick,
  idleLabel,
  loadingLabel,
  successLabel = 'Complete',
  errorLabel = 'Retry',
  progressPercent = null,
  icon: Icon,
  disabled = false,
  variant = 'primary',
  className = '',
}) {
  const prefersReduced = useReducedMotion();
  const isLoading = status === 'loading';
  const isSuccess = status === 'success';
  const isError = status === 'error';

  const baseStyle =
    variant === 'primary'
      ? 'bg-indigo-600 hover:bg-indigo-500 text-white border-indigo-500/60 shadow-glow'
      : 'bg-slate-800 hover:bg-slate-700 text-slate-100 border-slate-700';

  const statusStyle = isSuccess
    ? 'bg-emerald-600/90 border-emerald-400/50 text-white'
    : isError
    ? 'bg-rose-600/90 border-rose-400/50 text-white hover:bg-rose-500'
    : baseStyle;

  return (
    <motion.button
      type="button"
      disabled={disabled || isLoading}
      onClick={onClick}
      whileHover={prefersReduced || isLoading ? {} : { y: -1 }}
      whileTap={prefersReduced || isLoading ? {} : { scale: 0.98 }}
      layout
      transition={{ duration: 0.2 }}
      className={`relative overflow-hidden inline-flex items-center justify-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-medium transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 ${statusStyle} ${
        disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
      } ${className}`}
    >
      {isLoading && typeof progressPercent === 'number' && (
        <span
          className="absolute inset-y-0 left-0 bg-white/15 transition-all duration-300"
          style={{ width: `${Math.min(100, Math.max(0, progressPercent))}%` }}
        />
      )}

      <AnimatePresence mode="wait" initial={false}>
        {isLoading ? (
          <motion.span
            key="loading"
            initial={prefersReduced ? {} : { opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={prefersReduced ? {} : { opacity: 0, y: -4 }}
            transition={{ duration: 0.15 }}
            className="relative z-10 flex items-center gap-2"
          >
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>
              {loadingLabel}
              {typeof progressPercent === 'number' ? ` (${Math.round(progressPercent)}%)` : ''}
            </span>
          </motion.span>
        ) : isSuccess ? (
          <motion.span
            key="success"
            initial={prefersReduced ? {} : { opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={prefersReduced ? {} : { opacity: 0 }}
            transition={{ duration: 0.18 }}
            className="relative z-10 flex items-center gap-2"
          >
            <Check className="h-4 w-4" />
            <span>{successLabel}</span>
          </motion.span>
        ) : isError ? (
          <motion.span
            key="error"
            initial={prefersReduced ? {} : { opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={prefersReduced ? {} : { opacity: 0 }}
            className="relative z-10 flex items-center gap-2"
          >
            <RotateCcw className="h-4 w-4" />
            <span>{errorLabel}</span>
          </motion.span>
        ) : (
          <motion.span
            key="idle"
            initial={prefersReduced ? {} : { opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={prefersReduced ? {} : { opacity: 0, y: -4 }}
            transition={{ duration: 0.15 }}
            className="relative z-10 flex items-center gap-2"
          >
            {Icon && <Icon className="h-4 w-4" />}
            <span>{idleLabel}</span>
          </motion.span>
        )}
      </AnimatePresence>
    </motion.button>
  );
}

/**
 * Reusable Animated Card with subtle lift on hover & compression on tap
 */
export function AnimatedCard({ children, className = '', onClick }) {
  const prefersReduced = useReducedMotion();
  return (
    <motion.div
      onClick={onClick}
      whileHover={prefersReduced ? {} : { y: -3 }}
      whileTap={prefersReduced || !onClick ? {} : { scale: 0.99 }}
      transition={{ duration: 0.2, ease: 'easeOut' }}
      className={`rounded-2xl border border-slate-800/90 bg-surface/90 shadow-soft transition-colors duration-200 hover:border-indigo-500/40 ${className}`}
    >
      {children}
    </motion.div>
  );
}

/**
 * Reusable Animated Modal with Escape-to-close and backdrop click
 */
export function AnimatedModal({ open, onClose, title, children, maxWidth = 'max-w-lg' }) {
  const prefersReduced = useReducedMotion();

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
          />
          <motion.div
            role="dialog"
            aria-modal="true"
            initial={prefersReduced ? { opacity: 0 } : { opacity: 0, scale: 0.95, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={prefersReduced ? { opacity: 0 } : { opacity: 0, scale: 0.96, y: 6 }}
            transition={{ duration: 0.24, ease: 'easeOut' }}
            className={`relative z-10 w-full ${maxWidth} rounded-2xl border border-slate-800 bg-surface p-6 shadow-2xl`}
          >
            {title && (
              <div className="mb-4 flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="text-lg font-semibold text-white">{title}</h3>
                <button
                  type="button"
                  onClick={onClose}
                  className="rounded-lg px-2 py-1 text-xs text-slate-400 hover:bg-slate-800 hover:text-white"
                >
                  Esc
                </button>
              </div>
            )}
            {children}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}

/**
 * Reusable Animated Sidebar with smooth collapse & label fade
 */
export function AnimatedSidebar({ collapsed, children, className = '' }) {
  const prefersReduced = useReducedMotion();
  return (
    <motion.aside
      animate={{ width: collapsed ? 72 : 248 }}
      transition={prefersReduced ? { duration: 0.05 } : { duration: 0.24, ease: 'easeInOut' }}
      className={`shrink-0 overflow-hidden border-r border-slate-800/90 bg-surface/95 ${className}`}
    >
      {children}
    </motion.aside>
  );
}

/**
 * Reusable Toast Item
 */
export function AnimatedToast({ toast, onDismiss }) {
  const prefersReduced = useReducedMotion();
  const styles =
    toast.type === 'success'
      ? 'border-emerald-500/40 bg-emerald-950/90 text-emerald-100'
      : toast.type === 'warning'
      ? 'border-amber-500/40 bg-amber-950/90 text-amber-100'
      : 'border-rose-500/40 bg-rose-950/90 text-rose-100';

  return (
    <motion.div
      layout
      initial={prefersReduced ? { opacity: 0 } : { opacity: 0, x: 24, scale: 0.96 }}
      animate={{ opacity: 1, x: 0, scale: 1 }}
      exit={prefersReduced ? { opacity: 0 } : { opacity: 0, x: 24, scale: 0.96 }}
      transition={{ duration: 0.22 }}
      className={`pointer-events-auto flex items-start gap-3 rounded-xl border px-4 py-3 shadow-xl backdrop-blur-md ${styles}`}
    >
      {toast.type === 'success' ? (
        <Check className="h-4 w-4 shrink-0 text-emerald-400 mt-0.5" />
      ) : (
        <AlertCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
      )}
      <div className="min-w-0 flex-1">
        {toast.title && <p className="text-xs font-semibold">{toast.title}</p>}
        <p className="text-xs opacity-90">{toast.message}</p>
      </div>
      <button
        type="button"
        onClick={() => onDismiss(toast.id)}
        className="text-xs opacity-60 hover:opacity-100"
      >
        ✕
      </button>
    </motion.div>
  );
}
