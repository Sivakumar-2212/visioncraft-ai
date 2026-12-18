import React, { useEffect, useState } from 'react';
import { CheckCircle2, KeyRound, ShieldAlert, Sliders } from 'lucide-react';
import {
  AnimatedCard,
  AnimatedToggle,
  GlidePillTabs,
  ProgressActionButton,
} from '../animations/MotionPrimitives';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { api } from '../services/api';

const PROVIDER_TABS = [
  { id: 'gemini', label: 'Gemini Vision' },
  { id: 'openai', label: 'OpenAI Vision' },
  { id: 'demo', label: 'Demo Mode' },
];

export default function SettingsPage() {
  const { user, updatePreferences } = useAuth();
  const { pushToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [darkTheme, setDarkTheme] = useState((user?.preferred_theme || 'dark') === 'dark');
  const [provider, setProvider] = useState(user?.preferred_provider || 'gemini');
  const [autoRefine, setAutoRefine] = useState(user?.auto_refine_default ?? true);
  const [providerInfo, setProviderInfo] = useState(null);
  const [saveStatus, setSaveStatus] = useState('idle');

  useEffect(() => {
    api.providers().then(setProviderInfo).catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaveStatus('loading');
    try {
      await updatePreferences({
        full_name: fullName,
        preferred_theme: darkTheme ? 'dark' : 'light',
        preferred_provider: provider,
        auto_refine_default: autoRefine,
      });
      setSaveStatus('success');
      pushToast({ title: 'Preferences saved', message: 'Your studio configuration is updated.' });
      setTimeout(() => setSaveStatus('idle'), 1200);
    } catch (err) {
      setSaveStatus('error');
      pushToast({ type: 'error', title: 'Save failed', message: err.message });
    }
  };

  return (
    <div className="mx-auto max-w-4xl p-6 lg:p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Studio Settings</h1>
        <p className="mt-1 text-sm text-slate-400">
          Manage profile preferences, theme, and server-side AI provider configuration.
        </p>
      </div>

      <AnimatedCard className="p-6 space-y-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Sliders className="h-4 w-4 text-indigo-400" />
          <span>Profile & Interface</span>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-xl border border-slate-800 bg-canvas px-3.5 py-2.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">Email</label>
            <input
              type="email"
              disabled
              value={user?.email || ''}
              className="w-full rounded-xl border border-slate-800 bg-canvas/50 px-3.5 py-2.5 text-sm text-slate-400 cursor-not-allowed"
            />
          </div>
        </div>

        <div className="space-y-4 border-t border-slate-800 pt-4">
          <AnimatedToggle
            id="theme-toggle"
            checked={darkTheme}
            onChange={setDarkTheme}
            label="Dark-First Studio Theme"
            description="Toggle between deep navy dark mode and high-contrast light surface."
          />
          <AnimatedToggle
            id="autorefine-toggle"
            checked={autoRefine}
            onChange={setAutoRefine}
            label="Enable Automatic Visual Refinement"
            description="Automatically run Playwright + SSIM diff refinement iterations after code generation."
          />
        </div>
      </AnimatedCard>

      <AnimatedCard className="p-6 space-y-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <KeyRound className="h-4 w-4 text-cyan-400" />
          <span>AI Provider Configuration (Server-Side)</span>
        </div>

        <p className="text-xs text-slate-400 leading-relaxed">
          API keys are configured strictly through server-side environment variables in{' '}
          <code className="rounded bg-slate-800 px-1.5 py-0.5 text-indigo-300">.env</code> and never
          exposed to the browser. If no key is configured, VisionCraft clearly labels runs as{' '}
          <strong>Demo Mode</strong>.
        </p>

        <div>
          <label className="mb-2 block text-xs font-medium text-slate-300">
            Preferred Multimodal Provider
          </label>
          <GlidePillTabs
            tabs={PROVIDER_TABS}
            activeTab={provider}
            onChange={setProvider}
            layoutGroupId="settings-provider-tabs"
          />
        </div>

        {providerInfo && (
          <div className="grid gap-3 sm:grid-cols-2 pt-2">
            <div className="rounded-xl border border-slate-800 bg-canvas p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-white">GEMINI_API_KEY</span>
                {providerInfo.gemini_configured ? (
                  <span className="inline-flex items-center gap-1 text-xs text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Configured
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs text-amber-400">
                    <ShieldAlert className="h-3.5 w-3.5" /> Missing
                  </span>
                )}
              </div>
              <p className="mt-1 text-[11px] text-slate-400">Model: {providerInfo.gemini_model}</p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-canvas p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-white">OPENAI_API_KEY</span>
                {providerInfo.openai_configured ? (
                  <span className="inline-flex items-center gap-1 text-xs text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Configured
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs text-amber-400">
                    <ShieldAlert className="h-3.5 w-3.5" /> Missing
                  </span>
                )}
              </div>
              <p className="mt-1 text-[11px] text-slate-400">Model: {providerInfo.openai_model}</p>
            </div>
          </div>
        )}

        <div className="flex justify-end pt-2">
          <ProgressActionButton
            status={saveStatus}
            onClick={handleSave}
            idleLabel="Save Preferences"
            loadingLabel="Saving..."
            successLabel="Saved"
          />
        </div>
      </AnimatedCard>
    </div>
  );
}
