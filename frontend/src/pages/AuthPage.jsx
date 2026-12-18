import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Lock, Mail, Sparkles, User } from 'lucide-react';
import { GlidePillTabs, ProgressActionButton } from '../animations/MotionPrimitives';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function AuthPage() {
  const [searchParams] = useSearchParams();
  const initialMode = searchParams.get('mode') === 'register' ? 'register' : 'login';
  const [mode, setMode] = useState(initialMode);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [status, setStatus] = useState('idle');
  const [errorMsg, setErrorMsg] = useState('');

  const { login, register } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e?.preventDefault();
    setErrorMsg('');
    setStatus('loading');
    try {
      if (mode === 'register') {
        await register(fullName, email, password);
        pushToast({ title: 'Workspace Ready', message: 'Account created successfully.' });
      } else {
        await login(email, password);
        pushToast({ title: 'Welcome back', message: 'Signed in to VisionCraft AI.' });
      }
      setStatus('success');
      setTimeout(() => navigate('/dashboard'), 300);
    } catch (err) {
      setStatus('error');
      setErrorMsg(err.message || 'Authentication failed.');
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas bg-grid-pattern p-4">
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="w-full max-w-md rounded-2xl border border-slate-800 bg-surface/95 p-7 shadow-2xl"
      >
        <div className="mb-6 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-400 text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <span className="text-sm font-bold text-white">VisionCraft AI</span>
          </Link>

          <GlidePillTabs
            size="sm"
            layoutGroupId="auth-mode-tabs"
            activeTab={mode}
            onChange={(tab) => {
              setMode(tab);
              setErrorMsg('');
              setStatus('idle');
            }}
            tabs={[
              { id: 'login', label: 'Sign In' },
              { id: 'register', label: 'Register' },
            ]}
          />
        </div>

        <h1 className="text-xl font-bold text-white">
          {mode === 'register' ? 'Create your studio account' : 'Sign in to your studio'}
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          {mode === 'register'
            ? 'Start reverse-engineering screenshots into production React projects.'
            : 'Access your projects, generated components, and visual comparisons.'}
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {mode === 'register' && (
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Full Name</label>
              <div className="relative">
                <User className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <input
                  type="text"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Alex Rivera"
                  className="w-full rounded-xl border border-slate-800 bg-canvas py-2.5 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
                />
              </div>
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">Email</label>
            <div className="relative">
              <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full rounded-xl border border-slate-800 bg-canvas py-2.5 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                className="w-full rounded-xl border border-slate-800 bg-canvas py-2.5 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          {errorMsg && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              {errorMsg}
            </div>
          )}

          <ProgressActionButton
            status={status}
            onClick={handleSubmit}
            idleLabel={mode === 'register' ? 'Create Account' : 'Sign In'}
            loadingLabel={mode === 'register' ? 'Creating account...' : 'Signing in...'}
            successLabel="Authenticated"
            errorLabel="Try Again"
            className="w-full"
          />
        </form>
      </motion.div>
    </div>
  );
}
